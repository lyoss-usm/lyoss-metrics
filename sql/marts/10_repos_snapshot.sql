-- repos_snapshot (docs/dashboard.md): una fila por repo con su estado en la ultima ejecucion
-- completa de la tarea `repos`. Sin historial.
CREATE OR REPLACE TABLE `{{marts}}.repos_snapshot` AS
WITH ultima_repos AS (
  SELECT extraction_id
  FROM `{{marts}}.tareas_completas`
  WHERE task = 'repos'
  ORDER BY extraction_id DESC
  LIMIT 1
),
-- Ultima extraccion que escribio filas en alguna tabla raw de datos (completa o no).
-- Se lee de los metadatos (ultima modificacion de cada tabla): una sola consulta minima.
ultima_escritura AS (
  SELECT DATE(TIMESTAMP_MILLIS(MAX(last_modified_time))) AS fecha
  FROM `{{raw}}.__TABLES__`
  WHERE table_id != 'extractions'
),
ultimos AS (
  SELECT r.*, COALESCE(r.custom_display, r.name) AS display_base
  FROM `{{raw}}.repos` AS r
  JOIN ultima_repos USING (extraction_id)
  WHERE r.task = 'repos'
  QUALIFY ROW_NUMBER() OVER (PARTITION BY r.id ORDER BY r.page_number DESC) = 1
)
SELECT
  r.id AS repo_id,
  r.name,
  -- display_name debe ser unico para agrupar en el dashboard: si se repite, se agrega el nombre.
  IF(COUNT(*) OVER (PARTITION BY r.display_base) > 1,
     CONCAT(r.display_base, ' (', r.name, ')'), r.display_base) AS display_name,
  r.visibility,
  r.fork,
  r.archived,
  r.disabled,
  r.is_template,
  COALESCE(r.license_key, 'sin licencia') AS license,
  r.has_issues,
  r.has_projects,
  r.has_wiki,
  r.has_pages,
  r.has_discussions,
  r.allow_forking,
  COALESCE(r.pushed_at, r.created_at) AS pushed_at,
  DATE(r.run_at) AS snapshot_date,
  DATE(r.run_at) = (SELECT fecha FROM ultima_escritura) AS fresh
FROM ultimos AS r;
