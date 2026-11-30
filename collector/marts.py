"""Reconstruccion de los marts a partir de raw (docs/dashboard.md).

    python -m collector.marts

1. Ejecuta en orden los archivos de sql/marts/ sobre el dataset privado (todos los repos).
2. Copia cada mart publicable al dataset publico, filtrando por la visibilidad actual de los
   repos y quitando las columnas solo privadas.

Los SQL usan `{{raw}}` y `{{marts}}` en lugar del proyecto y dataset; se reemplazan aqui.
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
    table: str
    exclude: tuple[str, ...] = ()  # columnas que solo van en el dataset privado
    by_repo: bool = True           # filtrar por repo_id de repos publicos


# Marts que se publican. Un mart que no esta aqui solo existe en el dataset privado.
PUBLIC_COPIES = (
    PublicCopy("repos_snapshot", exclude=("name", "visibility")),
    PublicCopy("traffic_daily"),
    PublicCopy("traffic_referrers"),
)


@dataclass(frozen=True)
class Datasets:
    project: str
    raw: str
    marts: str
    public: Optional[str] = None  # None: no se generan copias publicas

    def fq(self, dataset: str) -> str:
        return f"{self.project}.{dataset}"


def render(sql: str, ds: Datasets) -> str:
    return sql.replace("{{raw}}", ds.fq(ds.raw)).replace("{{marts}}", ds.fq(ds.marts))


def public_copy_sql(copy: PublicCopy, ds: Datasets) -> str:
    assert ds.public is not None
    columns = f"* EXCEPT ({', '.join(copy.exclude)})" if copy.exclude else "*"
    source = f"`{ds.fq(ds.marts)}.{copy.table}`"
    sql = (f"CREATE OR REPLACE TABLE `{ds.fq(ds.public)}.{copy.table}` AS\n"
           f"SELECT {columns}\nFROM {source}")
    if copy.by_repo:
        sql += (f"\nWHERE repo_id IN (\n  SELECT repo_id FROM `{ds.fq(ds.marts)}.repos_snapshot`"
                f"\n  WHERE visibility = 'public'\n)")
    return sql


def sql_files(sql_dir: Path = SQL_DIR) -> list[Path]:
    return sorted(sql_dir.glob("*.sql"))


def build(ds: Datasets, run_query: Callable[[str], int], sql_dir: Path = SQL_DIR) -> bool:
    """Ejecuta todos los marts y sus copias publicas. `run_query` devuelve los bytes facturados
    y lanza excepcion si la consulta falla. Devuelve True si todo se ejecuto."""
    steps = [(path.stem, render(path.read_text(encoding="utf-8"), ds)) for path in sql_files(sql_dir)]
    if ds.public:
        steps += [(f"public.{c.table}", public_copy_sql(c, ds)) for c in PUBLIC_COPIES]

    total = 0
    for name, sql in steps:
        started = time.monotonic()
        try:
            billed = run_query(sql)
        except Exception:  # noqa: BLE001
            log.exception("[marts] %s fallo; se detiene la reconstruccion", name)
            return False
        total += billed
        log.info("[marts] %s ok: %d bytes facturados, %.1fs", name, billed, time.monotonic() - started)
    log.info("[marts] %d pasos ok, %d bytes facturados en total", len(steps), total)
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
