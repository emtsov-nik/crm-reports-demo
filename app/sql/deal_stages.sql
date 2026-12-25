-- Сделки на этапах: где сейчас сделки, созданные в периоде (или все открытые).
WITH first_event AS (
    SELECT lead_id, pipeline_id
    FROM (SELECT lead_id, pipeline_id,
                 ROW_NUMBER() OVER (PARTITION BY lead_id ORDER BY created_at, id) AS rn
          FROM events)
    WHERE rn = 1
),
last_move AS (
    SELECT lead_id, MAX(created_at) AS moved_at FROM events GROUP BY lead_id
)
SELECT CASE WHEN f.pipeline_id = 10 THEN 'kc'
            WHEN l.target_lead = 1 THEN 'target'
            ELSE 'mop' END                                   AS block,
       l.id, l.pipeline_id, l.status_id,
       COALESCE(l.object_type, 'Не указан')                  AS object_type,
       l.loss_reason,
       CASE WHEN l.status_id NOT IN (142, 143)
            THEN julianday(:now) - julianday(m.moved_at) END AS days_on_stage
FROM leads l
JOIN first_event f ON f.lead_id = l.id AND f.pipeline_id IN (10, 20)
LEFT JOIN last_move m ON m.lead_id = l.id
WHERE (:all_open = 1 AND l.status_id NOT IN (142, 143))
   OR (:all_open = 0 AND l.created_at >= :start AND l.created_at < :end);
