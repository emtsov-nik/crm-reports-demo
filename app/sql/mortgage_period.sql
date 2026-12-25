-- Сколько сделок прошли каждое событие за период, по ЖК.
SELECT 'application_at' AS event, COALESCE(complex, 'ЖК не указан') AS complex, id FROM leads
 WHERE pipeline_id = 30 AND application_at >= :start AND application_at < :end
UNION ALL SELECT 'bank_approved_at', COALESCE(complex, 'ЖК не указан'), id FROM leads
 WHERE pipeline_id = 30 AND bank_approved_at >= :start AND bank_approved_at < :end
UNION ALL SELECT 'object_approved_at', COALESCE(complex, 'ЖК не указан'), id FROM leads
 WHERE pipeline_id = 30 AND object_approved_at >= :start AND object_approved_at < :end
UNION ALL SELECT 'deal_signed_at', COALESCE(complex, 'ЖК не указан'), id FROM leads
 WHERE pipeline_id = 30 AND deal_signed_at >= :start AND deal_signed_at < :end
UNION ALL SELECT 'submitted_at', COALESCE(complex, 'ЖК не указан'), id FROM leads
 WHERE pipeline_id = 30 AND submitted_at >= :start AND submitted_at < :end
UNION ALL SELECT 'registered_at', COALESCE(complex, 'ЖК не указан'), id FROM leads
 WHERE pipeline_id = 30 AND registered_at >= :start AND registered_at < :end;
