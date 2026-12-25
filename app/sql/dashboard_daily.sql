SELECT date(created_at) AS day,
       SUM(pipeline_id = 10) AS kc,
       SUM(pipeline_id = 20) AS sales
FROM leads
WHERE pipeline_id IN (10, 20) AND created_at >= :start AND created_at < :end
GROUP BY day ORDER BY day;
