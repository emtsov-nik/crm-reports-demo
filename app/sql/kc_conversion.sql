-- Конверсия КЦ: каждая строка результата — сделка, попавшая в одну из колонок отчёта.
-- Итоги и расшифровки считаются из одного и того же набора строк, поэтому сходятся всегда.
WITH first_event AS (           -- в какой воронке сделка появилась
    SELECT lead_id, pipeline_id
    FROM (SELECT lead_id, pipeline_id,
                 ROW_NUMBER() OVER (PARTITION BY lead_id ORDER BY created_at, id) AS rn
          FROM events)
    WHERE rn = 1
),
kc_leads AS (                   -- лиды колл-центра; ответственный должен быть сотрудником КЦ
    SELECT l.*, u.name AS employee
    FROM leads l
    JOIN first_event f ON f.lead_id = l.id AND f.pipeline_id = 10
    JOIN users u ON u.id = l.responsible_user_id AND u.department = 'Call центр'
),
period_leads AS (
    SELECT * FROM kc_leads WHERE created_at >= :start AND created_at < :end
),
handed AS (                     -- передача в ОП = переход в «Успешно реализовано» воронки КЦ
    SELECT lead_id, MIN(created_at) AS handed_at
    FROM events
    WHERE pipeline_id = 10 AND status_id = 142 AND created_at >= :start AND created_at < :end
    GROUP BY lead_id
),
sales_from_kc AS (              -- сделки продаж, пришедшие из КЦ; сотрудник берётся из поля сделки
    SELECT s.*, COALESCE(u.name, 'Сотрудник КЦ не определён') AS employee,
           COALESCE(k.meeting_confirmed, s.meeting_confirmed) AS confirmed
    FROM leads s
    LEFT JOIN users u ON u.name = s.kc_responsible AND u.department = 'Call центр'
    LEFT JOIN leads k ON k.contact_id = s.contact_id AND k.pipeline_id = 10
    WHERE s.pipeline_id = 20 AND s.from_kc = 1
)
SELECT 'leads' AS category, employee, id AS lead_id FROM period_leads
UNION ALL
SELECT 'interest', p.employee, p.id
FROM period_leads p
WHERE EXISTS (SELECT 1 FROM events e
              WHERE e.lead_id = p.id AND e.pipeline_id = 10 AND e.status_id IN (103, 104, 105)
                AND e.created_at >= :start AND e.created_at < :end)
   OR p.id IN (SELECT lead_id FROM handed)          -- передача в ОП тоже подтверждает интерес
UNION ALL
SELECT CASE WHEN p.meeting_at IS NULL THEN 'handed_no_meeting' ELSE 'handed_meeting' END, p.employee, p.id
FROM period_leads p JOIN handed h ON h.lead_id = p.id
UNION ALL
SELECT 'handed_prev', k.employee, k.id
FROM kc_leads k JOIN handed h ON h.lead_id = k.id
WHERE k.created_at < :start
UNION ALL
SELECT CASE WHEN sale_type = 'Без агентства' AND confirmed = 1 THEN 'met_direct'
            WHEN sale_type = 'Другие агентства' THEN 'met_agency'
            WHEN sale_type = 'Без агентства' THEN 'met_unconfirmed'
            ELSE 'met_no_type' END,
       employee, id
FROM sales_from_kc
WHERE office_visit_at >= :start AND office_visit_at < :end
UNION ALL
SELECT 'not_held', employee, id
FROM sales_from_kc
WHERE status_id = 143 AND closed_at >= :start AND closed_at < :end AND office_visit_at IS NULL
UNION ALL
SELECT 'basket', p.employee, p.id
FROM period_leads p
WHERE p.status_id = 143 AND p.closed_at >= :start AND p.closed_at < :end;
