-- traffic_referrers (docs/dashboard.md): origenes de visitas de los ultimos 14 dias por repo.
-- Estrategia A: por repo, las filas de la ultima tarea completa `traffic_referrers:{repo_id}`.
-- Un repo cuya ultima tarea completa no trajo filas no aparece (sin visitas con origen).
CREATE OR REPLACE TABLE `{{marts}}.traffic_referrers` AS
WITH ultima_tarea AS (
  SELECT task, ARRAY_AGG(extraction_id ORDER BY extraction_id DESC LIMIT 1)[OFFSET(0)] AS extraction_id
  FROM `{{marts}}.tareas_completas`
  WHERE familia = 'traffic_referrers'
  GROUP BY task
)
SELECT
  r.repo_id,
  COALESCE(s.display_name, CAST(r.repo_id AS STRING)) AS display_name,
  r.referrer,
  r.count AS views,
  r.uniques AS views_uniques,
  DATE(r.run_at) AS snapshot_date
FROM `{{raw}}.traffic_referrers` AS r
JOIN ultima_tarea USING (extraction_id, task)
LEFT JOIN `{{marts}}.repos_snapshot` AS s USING (repo_id);
