-- Verificacion de los marts contra raw. Cada fila es un control; `ok` debe ser true en todas.
-- Uso (reemplazar los datasets si no son los de desarrollo):
--   bq query --use_legacy_sql=false --format=pretty < sql/verificar_marts.sql
-- Datasets: raw, marts_dev (privado), marts_dev_public (publico).

WITH
-- Control independiente de traffic_daily: ultima captura por repo y dia leida directo de raw.
-- Solo valido mientras no haya tareas de trafico incompletas (hoy no hay ninguna).
views_raw AS (
  SELECT repo_id, DATE(timestamp) AS d,
         ARRAY_AGG(count ORDER BY extraction_id DESC LIMIT 1)[OFFSET(0)] AS c
  FROM raw.traffic_views GROUP BY 1, 2
),
publicos AS (
  SELECT repo_id FROM marts_dev.repos_snapshot WHERE visibility = 'public'
)
SELECT 'traffic_daily: una fila por repo y dia' AS control,
       COUNT(*) = COUNT(DISTINCT FORMAT('%d-%t', repo_id, date)) AS ok
FROM marts_dev.traffic_daily
UNION ALL
SELECT 'traffic_daily: views igual a la ultima captura de raw',
       COUNTIF(m.views IS DISTINCT FROM v.c) = 0
FROM views_raw AS v
FULL JOIN marts_dev.traffic_daily AS m ON m.repo_id = v.repo_id AND m.date = v.d
UNION ALL
SELECT 'traffic_daily: los ultimos 3 dias no son maduros',
       COUNTIF(mature AND date > DATE_SUB(CURRENT_DATE(), INTERVAL 3 DAY)) = 0
FROM marts_dev.traffic_daily
UNION ALL
SELECT 'publico: repos_snapshot solo con repos publicos',
       COUNT(*) = (SELECT COUNT(*) FROM publicos)
       AND COUNTIF(repo_id NOT IN (SELECT repo_id FROM publicos)) = 0
FROM marts_dev_public.repos_snapshot
UNION ALL
SELECT 'publico: traffic_daily sin repos privados',
       COUNTIF(repo_id NOT IN (SELECT repo_id FROM publicos)) = 0
FROM marts_dev_public.traffic_daily
UNION ALL
SELECT 'publico: traffic_referrers sin repos privados',
       COUNTIF(repo_id NOT IN (SELECT repo_id FROM publicos)) = 0
FROM marts_dev_public.traffic_referrers
UNION ALL
SELECT 'publico: repo_topics sin repos privados',
       COUNTIF(repo_id NOT IN (SELECT repo_id FROM publicos)) = 0
FROM marts_dev_public.repo_topics
UNION ALL
SELECT 'publico: org_repos de trending_topics no supera al privado',
       COUNTIF(pub.org_repos > priv.org_repos) = 0
FROM marts_dev_public.trending_topics AS pub
JOIN marts_dev.trending_topics AS priv USING (topic)
UNION ALL
SELECT 'trending_rank igual en repo_topics y trending_topics',
       COUNTIF(a.trending_rank IS DISTINCT FROM b.trending_rank) = 0
FROM marts_dev.repo_topics AS a
JOIN marts_dev.trending_topics AS b USING (topic)
UNION ALL
SELECT 'trending_topics: ranking sin huecos ni repetidos',
       COUNT(DISTINCT trending_rank) = COUNT(*) AND MAX(trending_rank) = COUNT(*)
FROM marts_dev.trending_topics
UNION ALL
SELECT 'display_name unico en repos_snapshot',
       COUNT(*) = COUNT(DISTINCT display_name)
FROM marts_dev.repos_snapshot;
