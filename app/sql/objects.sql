-- Сводка по объектам: шахматка Profitbase + сделки amoCRM, связанные по «ID Помещения».
-- Раньше такую сводку собирали руками из двух выгрузок.
WITH deal AS (                      -- одна сделка продаж на объект: выигранная, иначе самая новая живая
    SELECT * FROM (
        SELECT l.*, ROW_NUMBER() OVER (
                   PARTITION BY l.property_id
                   ORDER BY l.status_id = 142 DESC, l.created_at DESC) AS rn
        FROM leads l
        WHERE l.pipeline_id = 20 AND l.property_id IS NOT NULL AND l.status_id <> 143)
    WHERE rn = 1
)
SELECT p.id, p.complex, p.liter, p.number, p.property_type, p.rooms, p.area, p.base_price,
       p.status                                            AS pb_status,
       CASE WHEN d.status_id = 142 THEN 'sold'
            WHEN d.id IS NOT NULL THEN 'booked'
            ELSE 'free' END                                AS crm_status,
       d.id AS lead_id, d.price, d.closed_at
FROM pb_properties p
LEFT JOIN deal d ON d.property_id = p.id
WHERE (:complex IS NULL OR p.complex = :complex)
ORDER BY p.complex, p.liter, p.id;
