"""Runner de marts (collector.marts): plantillas, copias publicas y orden. Sin BigQuery."""
import re

import pytest

from collector import marts
from collector.marts import Datasets, PublicCopy, PublicRebuild

DS = Datasets(project="p", raw="raw", marts="m", public="pub")


class FakeRunner:
    def __init__(self, fail_on: int | None = None):
        self.queries: list[str] = []
        self.fail_on = fail_on

    def __call__(self, sql: str) -> int:
        self.queries.append(sql)
        if len(self.queries) == self.fail_on:
            raise RuntimeError("fallo simulado")
        return 10


def test_render_reemplaza_datasets():
    sql = "SELECT * FROM `{{raw}}.repos` JOIN `{{marts}}.x` USING (id) JOIN `{{priv}}.v` USING (id)"
    assert marts.render(sql, DS) == \
        "SELECT * FROM `p.raw.repos` JOIN `p.m.x` USING (id) JOIN `p.m.v` USING (id)"
    # Version publica: {{marts}} apunta al publico, {{priv}} sigue en el privado.
    assert marts.render(sql, DS, target="pub") == \
        "SELECT * FROM `p.raw.repos` JOIN `p.pub.x` USING (id) JOIN `p.m.v` USING (id)"


@pytest.mark.parametrize("path", marts.sql_files(), ids=lambda p: p.name)
def test_sql_solo_usa_placeholders_conocidos(path):
    sql = path.read_text(encoding="utf-8")
    assert set(re.findall(r"\{\{(\w+)\}\}", sql)) <= {"raw", "marts", "priv"}
    rendered = marts.render(sql, DS)
    assert "{{" not in rendered
    # Toda tabla calificada apunta al proyecto: nada hardcodeado a un dataset concreto.
    code = re.sub(r"--.*", "", rendered)
    for ref in re.findall(r"`([^`]+)`", code):
        assert ref.startswith(("p.raw.", "p.m.")), ref


def test_cada_mart_crea_la_tabla_de_su_archivo():
    for path in marts.sql_files():
        table = marts.table_name(path)
        assert f"`{{{{marts}}}}.{table}`" in path.read_text(encoding="utf-8"), path.name


def test_marts_publicos_existen():
    tables = {marts.table_name(p) for p in marts.sql_files()}
    assert set(marts.PUBLIC) <= tables


def test_archivos_en_orden_y_tareas_completas_primero():
    names = [p.name for p in marts.sql_files()]
    assert names == sorted(names)
    assert names[0] == "00_tareas_completas.sql"


def test_copia_publica_filtra_por_repo_y_quita_columnas():
    sql = marts.public_copy_sql("t", PublicCopy(exclude=("name", "visibility")), DS)
    assert sql.startswith("CREATE OR REPLACE TABLE `p.pub.t` AS")
    assert "SELECT * EXCEPT (name, visibility)" in sql
    assert "FROM `p.m.t`" in sql
    assert "FROM `p.m.repos_snapshot`" in sql and "visibility = 'public'" in sql


def test_copia_publica_sin_filtro_ni_exclusiones():
    sql = marts.public_copy_sql("t", PublicCopy(by_repo=False), DS)
    assert "SELECT *\n" in sql and "WHERE" not in sql


def test_repos_snapshot_publico_sin_nombre_real():
    assert {"name", "visibility"} <= set(marts.PUBLIC["repos_snapshot"].exclude)


def test_cada_mart_publico_va_justo_despues_del_privado():
    names = [n for n, _ in marts.steps(DS)]
    for table in marts.PUBLIC:
        private = next(n for n in names if n.endswith(f"_{table}") and not n.startswith("public."))
        assert names[names.index(private) + 1] == f"public.{table}"


def test_rebuild_ejecuta_el_mismo_sql_contra_el_publico(tmp_path):
    (tmp_path / "10_t.sql").write_text("CREATE OR REPLACE TABLE `{{marts}}.t` AS SELECT * FROM `{{priv}}.v`")
    original = dict(marts.PUBLIC)
    marts.PUBLIC.clear()
    marts.PUBLIC["t"] = PublicRebuild()
    try:
        plan = marts.steps(DS, tmp_path)
    finally:
        marts.PUBLIC.clear()
        marts.PUBLIC.update(original)
    assert plan == [("10_t", "CREATE OR REPLACE TABLE `p.m.t` AS SELECT * FROM `p.m.v`"),
                    ("public.t", "CREATE OR REPLACE TABLE `p.pub.t` AS SELECT * FROM `p.m.v`")]


def test_build_ejecuta_todos_los_pasos():
    runner = FakeRunner()
    assert marts.build(DS, runner)
    assert len(runner.queries) == len(marts.sql_files()) + len(marts.PUBLIC)


def test_build_sin_dataset_publico_no_copia():
    runner = FakeRunner()
    assert marts.build(Datasets("p", "raw", "m"), runner)
    assert len(runner.queries) == len(marts.sql_files())


def test_build_se_detiene_en_el_primer_fallo():
    runner = FakeRunner(fail_on=1)
    assert not marts.build(DS, runner)
    assert len(runner.queries) == 1


def test_run_sin_configuracion_devuelve_2():
    assert marts.run(env={}) == 2


def test_datasets_from_env_publico_opcional():
    ds = marts.datasets_from_env({"PROYECTO": "p", "DATASET": "raw", "MARTS_DATASET": "m"})
    assert ds == Datasets("p", "raw", "m", None)
