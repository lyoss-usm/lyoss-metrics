"""Runner de marts (collector.marts): plantillas, copias publicas y orden. Sin BigQuery."""
import re

import pytest

from collector import marts
from collector.marts import Datasets, PublicCopy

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
    sql = "SELECT * FROM `{{raw}}.repos` JOIN `{{marts}}.x` USING (id)"
    assert marts.render(sql, DS) == "SELECT * FROM `p.raw.repos` JOIN `p.m.x` USING (id)"


@pytest.mark.parametrize("path", marts.sql_files(), ids=lambda p: p.name)
def test_sql_solo_usa_placeholders_conocidos(path):
    sql = path.read_text(encoding="utf-8")
    assert set(re.findall(r"\{\{(\w+)\}\}", sql)) <= {"raw", "marts"}
    rendered = marts.render(sql, DS)
    assert "{{" not in rendered
    # Toda tabla calificada apunta al proyecto: nada hardcodeado a un dataset concreto.
    code = re.sub(r"--.*", "", rendered)
    for ref in re.findall(r"`([^`]+)`", code):
        assert ref.startswith(("p.raw.", "p.m.")), ref


def test_archivos_en_orden_y_tareas_completas_primero():
    names = [p.name for p in marts.sql_files()]
    assert names == sorted(names)
    assert names[0] == "00_tareas_completas.sql"


def test_copia_publica_filtra_por_repo_y_quita_columnas():
    sql = marts.public_copy_sql(PublicCopy("t", exclude=("name", "visibility")), DS)
    assert sql.startswith("CREATE OR REPLACE TABLE `p.pub.t` AS")
    assert "SELECT * EXCEPT (name, visibility)" in sql
    assert "FROM `p.m.t`" in sql
    assert "FROM `p.m.repos_snapshot`" in sql and "visibility = 'public'" in sql


def test_copia_publica_sin_filtro_ni_exclusiones():
    sql = marts.public_copy_sql(PublicCopy("t", by_repo=False), DS)
    assert "SELECT *\n" in sql and "WHERE" not in sql


def test_repos_snapshot_publico_sin_nombre_real():
    copy = next(c for c in marts.PUBLIC_COPIES if c.table == "repos_snapshot")
    assert {"name", "visibility"} <= set(copy.exclude)


def test_build_ejecuta_privados_y_luego_publicos():
    runner = FakeRunner()
    assert marts.build(DS, runner)
    n_sql = len(marts.sql_files())
    assert len(runner.queries) == n_sql + len(marts.PUBLIC_COPIES)
    assert all("p.pub." not in q for q in runner.queries[:n_sql])
    assert all(q.startswith("CREATE OR REPLACE TABLE `p.pub.") for q in runner.queries[n_sql:])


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
