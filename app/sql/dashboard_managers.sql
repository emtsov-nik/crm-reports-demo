SELECT u.name, u.department,
       COUNT(*)                     AS won,
       SUM(l.price)                 AS revenue,
       CAST(AVG(l.price) AS INTEGER) AS avg_price
FROM leads l JOIN users u ON u.id = l.responsible_user_id
WHERE l.pipeline_id = 20 AND l.status_id = 142 AND l.closed_at >= :start AND l.closed_at < :end
GROUP BY u.id
ORDER BY revenue DESC;
