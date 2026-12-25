-- Ключевые цифры отдела продаж за период.
SELECT
    (SELECT COUNT(*) FROM leads WHERE pipeline_id IN (10, 20)
        AND created_at >= :start AND created_at < :end)                         AS new_leads,
    (SELECT COUNT(*) FROM leads WHERE pipeline_id = 20
        AND created_at >= :start AND created_at < :end)                         AS new_sales,
    (SELECT COUNT(*) FROM leads WHERE pipeline_id = 20 AND status_id = 142
        AND closed_at >= :start AND closed_at < :end)                           AS won,
    (SELECT COALESCE(SUM(price), 0) FROM leads WHERE pipeline_id = 20 AND status_id = 142
        AND closed_at >= :start AND closed_at < :end)                           AS revenue,
    (SELECT COUNT(*) FROM leads WHERE pipeline_id = 20
        AND office_visit_at >= :start AND office_visit_at < :end)               AS visits;
