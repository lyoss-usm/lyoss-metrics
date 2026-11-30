# Dashboard

## Preguntas que responde

**¿Nuestros repos reciben visitas?**
- Visitas por día, en total y por repo.
- Visitas del último mes por nivel (≤10 bajo, ≤50 medio, >50 alto), en total y por repo.

**¿Qué licencias usamos?**
- Repos por licencia, incluyendo "sin licencia".

**¿De dónde viene el tráfico?**
- Visitas de los últimos 14 días por origen.

**¿Ocupamos los tópicos en tendencia (últimos 7 días)?**
- % de los top 20 tópicos en tendencia presentes en al menos un repo nuestro. Si hay menos de 20 tópicos, el mart avisa en lugar de calcular.
- Repos de la organización con más tópicos en tendencia.
- Tópicos prominentes sin presencia en nuestros repos, por lenguaje principal.

**¿Se trabajan activamente los repos?**
- Commits, issues y PRs abiertas/cerradas por semana o mes, en total y por repo.
- % de PRs integradas vs cerradas sin integrar vs abiertas.
- Duración promedio abierta de PRs e issues.
- Workflows ejecutados por día y % por resultado (success vs failure/cancelled).
- Repos sin pushes, commits ni PRs en el último mes.
- Repos por antigüedad de `pushed_at`: <7 d, <30 d, <90 d, +90 d.

**¿Usamos las features de GitHub?**
- % de repos con Issues, Projects, Wiki, Pages, Discussions y Forking habilitados.
- Minutos totales de workflows completados (duración total, incluye la cola).

## Reglas de los marts

- Los marts se reconstruyen en cada actualización diaria a partir de raw (`sql/marts/`, en orden de archivo; `make marts` en local).
- Se publican en dos datasets: `marts` (privado, todos los repos) y `marts_public` (solo repos con visibilidad actual `public`, sin columnas privadas como `name` o `visibility`). Qué marts se publican y cómo se define en `PUBLIC` de `collector/marts.py`: los marts por repo se copian filtrados; los que agregan varios repos (como `trending_topics`) se reconstruyen con el mismo SQL sobre el dataset público, para que sus conteos no incluyan repos privados.
- Leen **tareas** completas, nunca extracciones: la vista `marts.tareas_completas` aplica la definición de [ingestion.md](ingestion.md).
- Cada consulta tiene `maximum_bytes_billed` (1 GB por defecto). BigQuery factura un mínimo de 10 MB por tabla referenciada: conviene evitar referencias innecesarias a tablas raw.
- Las métricas usan los datos disponibles aunque cubran menos que el período pedido, y señalan los períodos incompletos o no calculables.
- Las métricas de crecimiento necesitan al menos 2 días de datos.
- Las visitas son totales, no únicas.
- Cada mart marca los datos como provisionales o maduros. Un día de tráfico es maduro si existe una captura completa hecha al menos **3 días** después (medido: desde ese desfase GitHub ya no corrige los conteos).
- "Sin recolectar" se distingue de "cero" por la presencia de la tarea `commits:{repo_id}` en `extractions`.

## Marts

### repos_snapshot

Una fila por repo, con su estado en la última ejecución completa de la tarea `repos`. No guarda historial; un repo eliminado o transferido desaparece. Responde licencias, features habilitadas y antigüedad de `pushed_at`.

| Tipo | Campo | Descripción |
| --- | --- | --- |
| INT64 | repo_id | `repos.id` |
| STRING | name | nombre actual (solo privado) |
| STRING | display_name | nombre para vistas, único: `custom_display` (o `name` si es null); si se repite, `custom_display (name)` |
| STRING | visibility | visibilidad actual (solo privado) |
| BOOLEAN | fork, archived, disabled, is_template | banderas del repo |
| STRING | license | `license_key`, o "sin licencia" |
| BOOLEAN | has_issues, has_projects, has_wiki, has_pages, has_discussions, allow_forking | features habilitadas |
| TIMESTAMP | pushed_at | último push; si es null, `created_at` |
| DATE | snapshot_date | fecha UTC de `run_at` de la extracción de origen |
| BOOLEAN | fresh | `snapshot_date` coincide con la fecha de la última escritura en alguna tabla raw de datos (metadatos `__TABLES__`) |

Decisiones: una foto vieja se muestra con `fresh = false` hasta que haya una nueva; la categoría de `pushed_at` se calcula en el dashboard; lenguaje y tópicos viven en `repo_topics`.

### traffic_daily

Una fila por repo y día UTC (estrategia B: la última versión vista de cada día). GitHub entrega 14 días por consulta, incluidos los días en cero; el día actual llega parcial y figura como no maduro. Responde visitas por día y visitas del último mes por nivel.

| Tipo | Campo | Descripción |
| --- | --- | --- |
| INT64 | repo_id | id del repo |
| STRING | display_name | de `repos_snapshot` (el id si el repo ya no existe) |
| DATE | date | día UTC |
| INT64 | views, views_uniques | vistas totales y visitantes únicos del día |
| INT64 | clones, clones_uniques | clones totales y únicos del día |
| BOOLEAN | mature | el día ya no cambiará |

### traffic_referrers

Orígenes de las visitas de los últimos 14 días por repo (estrategia A: la última tarea completa de cada repo). Un repo sin orígenes no tiene filas.

| Tipo | Campo | Descripción |
| --- | --- | --- |
| INT64 | repo_id | id del repo |
| STRING | display_name | de `repos_snapshot` |
| STRING | referrer | dominio de origen |
| INT64 | views, views_uniques | vistas totales y únicas desde ese origen |
| DATE | snapshot_date | fecha de la captura |

### Tendencias

Fuente: la última ejecución completa de `trending_repos` (repos creados en los últimos 7 días, top 100 por estrellas). El ranking de tópicos ordena por cantidad de repos en tendencia con el tópico, luego por estrellas y luego alfabéticamente; es el mismo en ambos marts.

**trending_topics**: una fila por tópico en tendencia.

| Tipo | Campo | Descripción |
| --- | --- | --- |
| STRING | topic | tópico |
| INT64 | trending_rank | posición en el ranking (1 = más presente) |
| INT64 | trending_repos, stars | repos en tendencia con el tópico y sus estrellas |
| STRING | main_language | lenguaje más frecuente entre esos repos ("sin lenguaje" si ninguno lo declara) |
| INT64 | org_repos | repos de la organización con el tópico (0 = sin presencia) |
| INT64 | topics_total | tópicos distintos en la captura; si es < 20, el % del top 20 no es calculable |
| DATE | snapshot_date | fecha de la captura |

**repo_topics**: una fila por repo de la organización y tópico.

| Tipo | Campo | Descripción |
| --- | --- | --- |
| INT64 | repo_id | id del repo |
| STRING | display_name | de `repos_snapshot` |
| STRING | language | lenguaje principal del repo |
| STRING | topic | tópico del repo |
| INT64 | trending_rank | posición del tópico en tendencias (null si no está) |

Preguntas: % del top 20 con presencia = tópicos con `trending_rank <= 20` y `org_repos > 0`, dividido por 20; repos con más tópicos en tendencia = `repo_topics` con `trending_rank` no nulo, por repo; tópicos sin presencia = `trending_topics` con `org_repos = 0`, por `main_language`.

### Pendientes

Actividad (workflows y, tras la ingesta GraphQL, commits, PRs e issues). Verificación de los marts contra raw: `sql/verificar_marts.sql`.
