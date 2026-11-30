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

- Los marts se reconstruyen en cada actualización diaria a partir de raw y se publican en dos destinos: privado (todos los repos) y público (solo visibilidad actual `public`). No llevan columna de visibilidad.
- Leen **tareas** completas, nunca extracciones (ver [ingestion.md](ingestion.md)).
- Las métricas usan los datos disponibles aunque cubran menos que el período pedido, y señalan los períodos incompletos o no calculables.
- Las métricas de crecimiento necesitan al menos 2 días de datos.
- Las visitas son totales, no únicas.
- Cada mart marca los datos como provisionales o maduros. Criterio de madurez de un día de tráfico: existe una versión capturada al menos *X* días después (X pendiente de medir con datos reales).
- "Sin recolectar" se distingue de "cero" por la presencia de la tarea `commits:{repo_id}` en `extractions`.

## Marts

### repos_snapshot

Una fila por repo, con su estado en la última ejecución completa de la tarea `repos`. No guarda historial; un repo eliminado o transferido desaparece. Responde licencias, features habilitadas y antigüedad de `pushed_at`.

| Tipo | Campo | Descripción |
| --- | --- | --- |
| INT64 | repo_id | `repos.id` |
| STRING | name | nombre actual |
| STRING | display_name | nombre para vistas públicas (`custom_display`) |
| BOOLEAN | fork, archived, disabled, is_template | banderas del repo |
| STRING | license | `license_key`, o "sin licencia" |
| BOOLEAN | has_issues, has_projects, has_wiki, has_pages, has_discussions, allow_forking | features habilitadas |
| TIMESTAMP | pushed_at | último push; si es null, `created_at` |
| DATE | snapshot_date | fecha UTC de `run_at` de la extracción de origen |
| BOOLEAN | fresh | `snapshot_date` coincide con la fecha de la última extracción que escribió filas en alguna tabla raw de datos |

Decisiones: una foto vieja se muestra con `fresh = false` hasta que haya una nueva; la categoría de `pushed_at` se calcula en el dashboard; lenguaje y tópicos viven en el mart de tendencias.

### Pendientes

Tráfico, tendencias y actividad.
