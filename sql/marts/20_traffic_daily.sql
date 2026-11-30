-- traffic_daily (docs/dashboard.md): una fila por repo y dia UTC con vistas y clones.
-- Estrategia B: por (repo_id, dia), la ultima version vista en una tarea completa.
-- Un dia es maduro cuando alguna captura completa se hizo al menos 3 dias despues (X = 3).
CREATE OR REPLACE TABLE `{{marts}}.traffic_daily` AS
WITH capturas AS (
  SELECT 'views' AS metrica, v.repo_id, DATE(v.timestamp) AS fecha, v.count, v.uniques,
         v.extraction_id, DATE_DIFF(DATE(v.run_at), DATE(v.timestamp), DAY) AS desfase
  FROM `{{raw}}.traffic_views` AS v
  JOIN `{{marts}}.tareas_completas` AS t USING (extraction_id, task)
  UNION ALL
  SELECT 'clones', c.repo_id, DATE(c.timestamp), c.count, c.uniques,
         c.extraction_id, DATE_DIFF(DATE(c.run_at), DATE(c.timestamp), DAY)
  FROM `{{raw}}.traffic_clones` AS c
  JOIN `{{marts}}.tareas_completas` AS t USING (extraction_id, task)
),
ultima AS (
  SELECT
    metrica, repo_id, fecha,
    ARRAY_AGG(STRUCT(count, uniques) ORDER BY extraction_id DESC LIMIT 1)[OFFSET(0)] AS v,
    MAX(desfase) >= 3 AS madura
  FROM capturas
  GROUP BY metrica, repo_id, fecha
),
dias AS (
  SELECT
    repo_id, fecha,
    ANY_VALUE(IF(metrica = 'views', v, NULL)) AS views,
    ANY_VALUE(IF(metrica = 'clones', v, NULL)) AS clones,
    LOGICAL_AND(madura) AS mature
  FROM ultima
  GROUP BY repo_id, fecha
)
SELECT
  d.repo_id,
  COALESCE(s.display_name, CAST(d.repo_id AS STRING)) AS display_name,
  d.fecha AS date,
  d.views.count AS views,
  d.views.uniques AS views_uniques,
  d.clones.count AS clones,
  d.clones.uniques AS clones_uniques,
  d.mature
FROM dias AS d
LEFT JOIN `{{marts}}.repos_snapshot` AS s USING (repo_id);
