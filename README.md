# lyoss-metrics

Métricas públicas de la organización LyOSS en GitHub: un ETL diario que recolecta datos de la API de GitHub, los almacena en BigQuery y los expone en un dashboard de Looker Studio.

## Cómo funciona

```
Cloud Scheduler (00:30 UTC) ──► Cloud Run Job (collector) ──► BigQuery raw ──► marts ──► Looker Studio
```

- **collector/**: recolector en Python. Lee la API REST y GraphQL de GitHub (autenticado como GitHub App) y carga las tablas `raw` con load jobs.
- **raw**: tablas append-only, espejo de la API, sin campos calculados.
- **marts**: tablas derivadas que alimentan el dashboard (público y privado). En diseño.

## Estructura

| Ruta | Contenido |
| --- | --- |
| `collector/` | Código del recolector |
| `tests/` | Tests unitarios (sin red ni credenciales) |
| `sql/` | DDL de las tablas raw (`ddl/`), marts (`marts/`) y consultas de verificación |
| `infra/` | Scripts `gcloud` para crear los recursos de GCP |
| `scripts/` | Utilidades (auditoría de endpoints de GitHub) |
| `docs/` | Documentación del producto |

## Documentación

- [docs/ingestion.md](docs/ingestion.md): flujo de una corrida, políticas de datos e infraestructura
- [docs/data-model.md](docs/data-model.md): tablas raw
- [docs/dashboard.md](docs/dashboard.md): preguntas que responde el dashboard y diseño de los marts

## Desarrollo

Requiere [uv](https://docs.astral.sh/uv/), Docker y `gcloud`.

```bash
cp .env.example .env   # completar valores
make install           # dependencias
make test              # tests unitarios
make help              # resto de comandos
```

## Seguridad

Ver [SECURITY.md](SECURITY.md).

## Licencia

Ver [LICENSE](LICENSE).
