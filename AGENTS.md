# lyoss-metrics

ETL diario de métricas de la organización LyOSS en GitHub: Cloud Run Job (Python) → BigQuery (`raw` → marts) → Looker Studio. Ver [README.md](README.md) y [docs/](docs/).

## Convenciones

- Idioma: español en código, comentarios y docs.
- El repo es público: nunca commitear secretos, `.env`, claves `.pem`/`.key` ni identificadores internos.
- Las tablas raw son append-only y espejo de la API, sin campos calculados. La lógica analítica va en los marts.
- Los marts leen tareas completas, nunca extracciones (ver `docs/ingestion.md`).
- Cargas a BigQuery con load jobs; esquemas explícitos definidos en `sql/ddl/`.
- Región de todo: `us-central1`. Mantener el uso dentro del Free Tier de GCP.
- Dependencias con `uv` (`pyproject.toml` + `uv.lock`).

## Comandos

`make help` lista todo. Los principales: `make install`, `make test`, `make run`, `make image`, `make push`.

## Antes de dar algo por hecho

- `make test` pasa.
- Cambios de esquema: actualizar `sql/ddl/`, `collector/mapping.py` y `docs/data-model.md` juntos.
- Cambios de flujo o políticas: actualizar `docs/ingestion.md`.
