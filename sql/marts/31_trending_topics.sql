-- trending_topics (docs/dashboard.md): ranking de topicos entre los repos en tendencia de la
-- ultima ejecucion completa de trending (repos creados en los ultimos 7 dias, top por estrellas).
-- Se reconstruye por separado en el dataset publico (PublicRebuild): `org_repos` cuenta los repos
-- de `{{marts}}.repo_topics`, que en la version publica solo incluye repos publicos.
CREATE OR REPLACE TABLE `{{marts}}.trending_topics` AS
WITH ultima_trending AS (
  SELECT extraction_id, task FROM `{{priv}}.tareas_completas`
  WHERE familia = 'trending_repos'
  ORDER BY extraction_id DESC LIMIT 1
),
por_topico AS (
  SELECT
    topic,
    COUNT(*) AS trending_repos,
    SUM(t.stargazers_count) AS stars,
    ARRAY_AGG(t.language IGNORE NULLS ORDER BY t.language) AS languages,
    ANY_VALUE(DATE(t.run_at)) AS snapshot_date
  FROM `{{raw}}.trending_repos` AS t
  JOIN ultima_trending USING (extraction_id, task)
  CROSS JOIN UNNEST(t.topics) AS topic
  GROUP BY topic
),
-- Lenguaje mas frecuente entre los repos en tendencia con el topico (empate: alfabetico).
lenguaje AS (
  SELECT topic, (
    SELECT l FROM UNNEST(languages) AS l GROUP BY l ORDER BY COUNT(*) DESC, l LIMIT 1
  ) AS main_language
  FROM por_topico
),
org AS (
  SELECT topic, COUNT(DISTINCT repo_id) AS org_repos
  FROM `{{marts}}.repo_topics`
  GROUP BY topic
)
SELECT
  p.topic,
  ROW_NUMBER() OVER (ORDER BY p.trending_repos DESC, p.stars DESC, p.topic) AS trending_rank,
  p.trending_repos,
  p.stars,
  COALESCE(l.main_language, 'sin lenguaje') AS main_language,
  COALESCE(o.org_repos, 0) AS org_repos,
  COUNT(*) OVER () AS topics_total,  -- si es < 20, el % del top 20 no es calculable
  p.snapshot_date
FROM por_topico AS p
JOIN lenguaje AS l USING (topic)
LEFT JOIN org AS o USING (topic);
