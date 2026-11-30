-- repo_topics (docs/dashboard.md): una fila por repo de la organizacion y topico, con su
-- posicion en el ranking de tendencias (null si no esta en tendencia).
-- Repos y topicos: ultima ejecucion completa de `repos`. Tendencias: ultima completa de trending.
CREATE OR REPLACE TABLE `{{marts}}.repo_topics` AS
WITH ultima_repos AS (
  SELECT extraction_id FROM `{{priv}}.tareas_completas`
  WHERE task = 'repos'
  ORDER BY extraction_id DESC LIMIT 1
),
ultima_trending AS (
  SELECT extraction_id, task FROM `{{priv}}.tareas_completas`
  WHERE familia = 'trending_repos'
  ORDER BY extraction_id DESC LIMIT 1
),
ranking AS (
  SELECT topic, ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC, SUM(t.stargazers_count) DESC, topic) AS trending_rank
  FROM `{{raw}}.trending_repos` AS t
  JOIN ultima_trending USING (extraction_id, task)
  CROSS JOIN UNNEST(t.topics) AS topic
  GROUP BY topic
)
SELECT
  r.id AS repo_id,
  s.display_name,
  r.language,
  topic,
  k.trending_rank
FROM `{{raw}}.repos` AS r
JOIN ultima_repos USING (extraction_id)
CROSS JOIN UNNEST(r.topics) AS topic
JOIN `{{priv}}.repos_snapshot` AS s ON s.repo_id = r.id
LEFT JOIN ranking AS k USING (topic)
WHERE r.task = 'repos';
