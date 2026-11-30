-- Tareas completas (docs/ingestion.md): una fila por extraction_id + task.
-- Completa = todas las paginas succeeded, page_number consecutivos desde 1 y la ultima con
-- has_more = false. Los marts solo leen datos de tareas presentes en esta vista.
CREATE OR REPLACE VIEW `{{marts}}.tareas_completas` AS
SELECT
  extraction_id,
  ANY_VALUE(run_at) AS run_at,
  task,
  SPLIT(task, ':')[OFFSET(0)] AS familia,
  COUNT(*) AS paginas
FROM `{{raw}}.extractions`
WHERE task != 'terminate'
GROUP BY extraction_id, task
HAVING COUNTIF(result != 'succeeded') = 0
  AND MIN(page_number) = 1
  AND MAX(page_number) = COUNT(*)
  AND COUNT(DISTINCT page_number) = COUNT(*)
  AND NOT ARRAY_AGG(has_more ORDER BY page_number DESC LIMIT 1)[OFFSET(0)];
