# Ingesta

Una corrida diaria carga las 12 tablas raw ([data-model.md](data-model.md)). Región de todos los recursos: `us-central1`.

## Corrida

`run_at` se toma una vez al inicio (UTC). `extraction_id` es `run_at` en microsegundos desde epoch: identifica la corrida y ordena "la última".

1. Tarea `repos`. Si queda incompleta, se omiten las tareas por repo.
2. Tareas independientes: `users`, `trending_repos:stars:100`.
3. Por cada repo de la lista del paso 1: `actions`, `commits`, `pull_requests`, `issues` y las cuatro `traffic_*`.
4. Si `repos` fue completa se escribe la fila `terminate` y el código de salida es 0; si no, no se escribe y el código es distinto de 0.

Una tarea por repo que falla no detiene la corrida. No hay reintentos de página, tarea ni job.

### Invariante de escritura por página

Una fila `succeeded` en `extractions` para la página *k* solo se escribe después de cargar los datos de esa página.

- Falla la llamada a la API: fila `failed` con `code` y `message`, y termina la tarea.
- Página sin filas: no hay carga de datos (no es error).
- Falla la carga de datos: no se escribe la fila de `extractions`, se registra en logs y termina la tarea.

## Políticas de datos

Las tablas raw solo reciben `INSERT`: no se modifican ni se borran.

Una **tarea** (`extraction_id` + `task`) está **completa** si todas sus filas son `succeeded`, sus `page_number` son consecutivos desde 1 y la última página tiene `has_more = false`. Los marts ignoran las tareas incompletas.

Estrategias de deduplicación para leer una tabla:

- **A**: filas de la última ejecución completa de la tarea.
- **B**: por clave natural, la última versión vista en cualquier ejecución completa.
- **C**: por clave natural y día UTC, la última ejecución completa del día.

| Tabla | Clave natural | Estrategia | `task` |
| --- | --- | --- | --- |
| repos | id | C | `repos` |
| trending_repos | id, attribute, top_limit | C | `trending_repos:{attribute}:{top_limit}` |
| users | id | A | `users` |
| actions | id | B | `actions:{repo_id}` |
| commits | sha, repo_id | A | `commits:{repo_id}` |
| pull_requests | id | A | `pull_requests:{repo_id}` |
| issues | id | A | `issues:{repo_id}` |
| traffic_views | repo_id, timestamp | B | `traffic_views:{repo_id}` |
| traffic_clones | repo_id, timestamp | B | `traffic_clones:{repo_id}` |
| traffic_referrers | repo_id, referrer | A | `traffic_referrers:{repo_id}` |
| traffic_paths | repo_id, path | A | `traffic_paths:{repo_id}` |

Casos borde: un 403 en `traffic_*` es aceptable (tarea `failed`); un repo vacío cuenta como `succeeded` con 0 filas; GraphQL con respuesta parcial se trata como error.

### Visibilidad

Hay un informe público (solo repos públicos) y uno privado (todo). El filtro usa la visibilidad **actual** del repo, no la histórica.

## Infraestructura

| Recurso | Configuración |
| --- | --- |
| BigQuery `raw` | Sin expiración. Tablas creadas por DDL ([sql/ddl](../sql/ddl)), particionadas por mes sobre `run_at`, clustering por `task` |
| Carga | Load jobs (`WRITE_APPEND`, `CREATE_NEVER`, esquema explícito). Sin streaming |
| Cloud Run Job | 1 tarea, `maxRetries = 0`, timeout 3600 s, 1 vCPU / 512 MiB |
| Cloud Scheduler | Diario 00:30 UTC, sin reintentos |
| Artifact Registry | Conserva las 2 últimas imágenes |
| Autenticación GitHub | GitHub App (JWT → token de instalación, 1 h), clave en Secret Manager |

Cuota a vigilar: 1.500 load jobs por tabla y día. `extractions` recibe una carga por página; con 100 repos serían ~830 por corrida.

Cuotas de GitHub: 5.000 req/h (REST) y 5.000 pts/h (GraphQL) por instalación; `/search` 30 req/min. Con menos de 100 repos la ingesta usa ~5 % de la cuota horaria.

### IAM

| Cuenta de servicio | Rol | Alcance |
| --- | --- | --- |
| `sa-collector` | `bigquery.jobUser` | proyecto |
| `sa-collector` | `bigquery.dataEditor` | dataset `raw` |
| `sa-collector` | `bigquery.dataEditor` | datasets `marts` y `marts_public` |
| `sa-collector` | `secretmanager.secretAccessor` | secreto de la GitHub App |
| `sa-scheduler` | `run.invoker` | el Cloud Run Job |

Permisos de la GitHub App (solo lectura): Metadata, Contents, Issues, Pull requests, Actions, Administration (tráfico) y, en la organización, Members y Custom properties.

### Costos

Budget del proyecto de 1 USD con alertas al 50/90/100 %. Load jobs y almacenamiento quedan dentro del Free Tier.

## Operación

- Revisión: Cloud Logging del job y `make verificar EID=<extraction_id>`.
- Una ejecución perdida se recupera lanzando el job a mano: es una extracción nueva e inofensiva por las estrategias A/B/C.
- Alerta de frescura (pendiente): consulta programada diaria a las 02:00 UTC que falla si no existe una fila `terminate` del día.
