-- Ипотека в работе: этап определяется по заполненным датам, а не по статусу в CRM.
-- Сделка стоит на последнем этапе, у которого заполнены его дата и все предыдущие.
SELECT id, COALESCE(complex, 'ЖК не указан') AS complex,
       CASE WHEN application_at IS NULL THEN 0
            WHEN bank_approved_at IS NULL THEN 1
            WHEN object_approved_at IS NULL THEN 2
            WHEN deal_signed_at IS NULL THEN 3
            WHEN submitted_at IS NULL THEN 4
            ELSE 5 END AS stage
FROM leads
WHERE pipeline_id = 30 AND status_id NOT IN (142, 143);
