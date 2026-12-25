-- Упрощённая схема по мотивам выгрузки amoCRM. В рабочей версии PostgreSQL,
-- а поля сделок лежат в отдельной таблице lead_custom_fields.
CREATE TABLE pipelines (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE pipeline_statuses (
    pipeline_id INTEGER NOT NULL REFERENCES pipelines(id),
    status_id INTEGER NOT NULL,           -- 142 и 143 общие для всех воронок, как в amoCRM
    name TEXT NOT NULL,
    sort INTEGER NOT NULL,
    PRIMARY KEY (pipeline_id, status_id)
);
CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT NOT NULL, department TEXT NOT NULL);
CREATE TABLE leads (
    id INTEGER PRIMARY KEY,
    pipeline_id INTEGER NOT NULL,
    status_id INTEGER NOT NULL,
    responsible_user_id INTEGER NOT NULL REFERENCES users(id),
    contact_id INTEGER NOT NULL,          -- сделки КЦ и продаж одного клиента связаны через контакт
    created_at TEXT NOT NULL,             -- московское время, 'YYYY-MM-DD HH:MM:SS'
    closed_at TEXT,
    price INTEGER,
    object_type TEXT,                     -- Квартира, Кладовая, Паркинг, Коммерция или пусто
    complex TEXT,
    property_id INTEGER,                  -- «ID Помещения»: ссылка на объект в Profitbase
    sale_type TEXT,                       -- Без агентства, Другие агентства или пусто
    loss_reason TEXT,
    target_lead INTEGER,                  -- 1, если лид целевой
    from_kc INTEGER NOT NULL DEFAULT 0,
    kc_responsible TEXT,                  -- имя сотрудника КЦ текстом, как в поле сделки
    meeting_at TEXT,
    meeting_confirmed INTEGER,            -- «Встреча подтверждена?»: 1, 0 или пусто
    office_visit_at TEXT,                 -- «Клиент пришёл в офис»
    application_at TEXT,                  -- даты этапов ипотеки
    bank_approved_at TEXT,
    object_approved_at TEXT,
    deal_signed_at TEXT,
    submitted_at TEXT,
    registered_at TEXT
);
CREATE INDEX ix_leads_contact ON leads(contact_id);
CREATE TABLE events (                     -- журнал смены этапов
    id INTEGER PRIMARY KEY,
    lead_id INTEGER NOT NULL REFERENCES leads(id),
    created_at TEXT NOT NULL,
    pipeline_id INTEGER NOT NULL,
    status_id INTEGER NOT NULL,
    from_pipeline_id INTEGER,
    from_status_id INTEGER
);
CREATE INDEX ix_events_lead ON events(lead_id, created_at);
CREATE INDEX ix_events_status ON events(pipeline_id, status_id, created_at);

-- Объекты из Profitbase (шахматка застройщика). В рабочей версии их забирает ETL по API.
CREATE TABLE pb_properties (
    id INTEGER PRIMARY KEY,
    complex TEXT NOT NULL,
    liter TEXT NOT NULL,
    number TEXT NOT NULL,
    property_type TEXT NOT NULL,          -- Квартира, Кладовая, Паркинг, Коммерция
    rooms INTEGER,
    area REAL NOT NULL,
    base_price INTEGER NOT NULL,
    status TEXT NOT NULL                  -- статус в Profitbase: free, booked, sold
);
