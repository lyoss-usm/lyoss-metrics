"""Reconstruccion de los marts a partir de raw (docs/dashboard.md).

    python -m collector.marts

Ejecuta en orden los archivos de sql/marts/ sobre el dataset privado (todos los repos). Justo
despues de cada mart publicable genera su version publica (solo repos con visibilidad actual
public), de una de dos formas:
- PublicCopy: copia el mart privado filtrando por repo y quitando columnas solo privadas.
- PublicRebuild: vuelve a ejecutar el mismo SQL contra el dataset publico. Para marts que
  agregan sobre varios repos (un filtro por repo no basta: los conteos incluirian privados).

Placeholders de los SQL: `{{raw}}`, `{{marts}}` (dataset destino: privado o publico) y
`{{priv}}` (siempre el privado; para vistas auxiliares que solo existen ahi).
Ante el primer fallo se detiene: los marts siguientes pueden depender del que fallo.
"""
import logging
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

log = logging.getLogger("collector.marts")

SQL_DIR = Path(__file__).resolve().parent.parent / "sql" / "marts"
LOCATION = "us-central1"
DEFAULT_MAX_BYTES = 1024 ** 3  # 1 GB por consulta; hoy cada una escanea KB


@dataclass(frozen=True)
class PublicCopy:
    exclude: tuple[str, ...] = ()  # columnas que solo van en el dataset privado
    by_repo: bool = True           # filtrar por repo_id de repos publicos


@dataclass(frozen=True)
class PublicRebuild:
    """El SQL lee sus repos desde `{{marts}}`, que en la version publica ya esta filtrado."""


# Marts que se publican, por nombre de tabla. Un mart que no esta aqui solo es privado.
PUBLIC: dict[str, PublicCopy | PublicRebuild] = {
    "repos_snapshot": PublicCopy(exclude=("name", "visibility")),
    "traffic_daily": PublicCopy(),
    "traffic_referrers": PublicCopy(),
    "repo_topics": PublicCopy(),
    "trending_topics": PublicRebuild(),
}


@dataclass(frozen=True)
class Datasets:
    project: str
    raw: str
    marts: str
    public: Optional[str] = None  # None: no se generan copias publicas

    def fq(self, dataset: str) -> str:
        return f"{self.project}.{dataset}"


def render(sql: str, ds: Datasets, target: Optional[str] = None) -> str:
    """`target`: dataset que reemplaza a {{marts}} (por defecto el privado)."""
    return (sql.replace("{{raw}}", ds.fq(ds.raw))
               .replace("{{priv}}", ds.fq(ds.marts))
               .replace("{{marts}}", ds.fq(target or ds.marts)))


def table_name(path: Path) -> str:
    """10_repos_snapshot.sql -> repos_snapshot"""
    return path.stem.split("_", 1)[1]


def public_copy_sql(table: str, copy: PublicCopy, ds: Datasets) -> str:
    assert ds.public is not None
    columns = f"* EXCEPT ({', '.join(copy.exclude)})" if copy.exclude else "*"
    source = f"`{ds.fq(ds.marts)}.{table}`"
    sql = (f"CREATE OR REPLACE TABLE `{ds.fq(ds.public)}.{table}` AS\n"
           f"SELECT {columns}\nFROM {source}")
    if copy.by_repo:
        sql += (f"\nWHERE repo_id IN (\n  SELECT repo_id FROM `{ds.fq(ds.marts)}.repos_snapshot`"
                f"\n  WHERE visibility = 'public'\n)")
    return sql


def sql_files(sql_dir: Path = SQL_DIR) -> list[Path]:
    return sorted(sql_dir.glob("*.sql"))


def steps(ds: Datasets, sql_dir: Path = SQL_DIR) -> list[tuple[str, str]]:
    """(nombre, sql) en orden de ejecucion: cada mart seguido de su version publica."""
    out: list[tuple[str, str]] = []
    for path in sql_files(sql_dir):
        sql, table = path.read_text(encoding="utf-8"), table_name(path)
        out.append((path.stem, render(sql, ds)))
        mode = PUBLIC.get(table)
        if ds.public is None or mode is None:
            continue
        if isinstance(mode, PublicRebuild):
            out.append((f"public.{table}", render(sql, ds, target=ds.public)))
        else:
            out.append((f"public.{table}", public_copy_sql(table, mode, ds)))
    return out


def build(ds: Datasets, run_query: Callable[[str], int], sql_dir: Path = SQL_DIR) -> bool:
    """Ejecuta todos los marts y sus versiones publicas. `run_query` devuelve los bytes
    facturados y lanza excepcion si la consulta falla. Devuelve True si todo se ejecuto."""
    plan = steps(ds, sql_dir)

    total = 0
    for name, sql in plan:
        started = time.monotonic()
        try:
            billed = run_query(sql)
        except Exception:  # noqa: BLE001
            log.exception("[marts] %s fallo; se detiene la reconstruccion", name)
            return False
        total += billed
        log.info("[marts] %s ok: %d bytes facturados, %.1fs", name, billed, time.monotonic() - started)
    log.info("[marts] %d pasos ok, %d bytes facturados en total", len(plan), total)
    return True


def bigquery_runner(project: str, max_bytes: int = DEFAULT_MAX_BYTES) -> Callable[[str], int]:
    from google.cloud import bigquery

    client = bigquery.Client(project=project, location=LOCATION)
    config = bigquery.QueryJobConfig(maximum_bytes_billed=max_bytes, use_legacy_sql=False)

    def run_query(sql: str) -> int:
        job = client.query(sql, job_config=config)
        job.result(retry=None)
        return job.total_bytes_billed or 0

    return run_query


def datasets_from_env(env=os.environ) -> Datasets:
    missing = [k for k in ("PROYECTO", "DATASET", "MARTS_DATASET") if not env.get(k)]
    if missing:
        raise ValueError("faltan variables de entorno: " + ", ".join(missing))
    return Datasets(project=env["PROYECTO"], raw=env["DATASET"], marts=env["MARTS_DATASET"],
                    public=env.get("MARTS_PUBLIC_DATASET") or None)


def run(env=os.environ) -> int:
    """0 ok, 1 fallo de algun mart, 2 configuracion invalida."""
    try:
        ds = datasets_from_env(env)
    except ValueError as e:
        log.error("configuracion invalida: %s", e)
        return 2
    max_bytes = int(env.get("MARTS_MAX_BYTES") or DEFAULT_MAX_BYTES)
    log.info("[marts] raw=%s marts=%s publico=%s", ds.raw, ds.marts, ds.public or "-")
    return 0 if build(ds, bigquery_runner(ds.project, max_bytes)) else 1


def main() -> None:
    from dotenv import load_dotenv

    from .main import build_log_handler

    logging.basicConfig(level=logging.INFO, handlers=[build_log_handler()])
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")  # no pisa el entorno real
    sys.exit(run())


if __name__ == "__main__":
    main()
