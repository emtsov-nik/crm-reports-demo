-- Выручка закрытых сделок по неделям (неделя начинается с понедельника).
SELECT date(closed_at, 'weekday 0', '-6 days') AS week_start,
       COUNT(*)                                AS won,
       COALESCE(SUM(price), 0)                 AS revenue
FROM leads
WHERE pipeline_id = 20 AND status_id = 142 AND closed_at >= :start AND closed_at < :end
GROUP BY week_start ORDER BY week_start;
