"""Отчёты. SQL лежит в app/sql, здесь сборка строк, итогов и расшифровок."""
import sqlite3
from collections import Counter, defaultdict
from datetime import date, timedelta
from functools import cache
from pathlib import Path

SQL_DIR = Path(__file__).parent / "sql"
OBJECT_TYPES = ["Квартира", "Кладовая", "Паркинг", "Коммерция", "Не указан"]
UNKNOWN_KC = "Сотрудник КЦ не определён"

KC_COLUMNS = [
    ("leads", "Лидов всего"),
    ("interest", "Подтвердили интерес"),
    ("handed_meeting", "Передано в ОП со встречей"),
    ("handed_no_meeting", "Передано в ОП без встречи"),
    ("handed_prev", "Передано из прошлых периодов"),
    ("met_direct", "Встреча проведена (прямая)"),
    ("met_agency", "Встреча проведена (агентская)"),
    ("not_held", "Встреча не проведена"),
    ("basket", "Корзина"),
]
KC_NOTES = {"met_unconfirmed": "встреч без подтверждения МОП", "met_no_type": "встреч без типа продажи"}
BLOCKS = [("kc", "Лиды КЦ", 10), ("target", "Целевые лиды продаж", 20), ("mop", "Созданные МОП", 20)]
MORTGAGE_STAGES = ["Заявка не подана", "Заявка подана", "Банк одобрил клиента", "Объект одобрен",
                   "Сделка подписана", "Подано в Росреестр"]
MORTGAGE_EVENTS = [("application_at", "Подано заявок"), ("bank_approved_at", "Одобрено банком"),
                   ("object_approved_at", "Одобрено объектов"), ("deal_signed_at", "Подписано сделок"),
                   ("submitted_at", "Подано в Росреестр"), ("registered_at", "Зарегистрировано")]


@cache
def sql(name: str) -> str:
    return (SQL_DIR / f"{name}.sql").read_text(encoding="utf-8")


def connect(path) -> sqlite3.Connection:
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def period(start: date, end: date) -> dict:
    return {"start": f"{start} 00:00:00", "end": f"{end + timedelta(days=1)} 00:00:00"}


def pct(part, whole):
    return round(100 * part / whole, 1) if whole else None


def data_range(conn) -> tuple[date, date]:
    first, last = conn.execute("SELECT min(date(created_at)), max(date(created_at)) FROM events").fetchone()
    return date.fromisoformat(first), date.fromisoformat(last)


def lead_details(conn, ids) -> list[dict]:
    """Строки расшифровки: по ним видно, из каких сделок сложилось число."""
    ids = sorted(set(ids))
    if not ids:
        return []
    marks = ",".join("?" * len(ids))
    rows = conn.execute(f"""
        SELECT l.id, l.created_at, p.name AS pipeline, s.name AS status, u.name AS responsible,
               l.complex, COALESCE(l.object_type, 'Не указан') AS object_type, l.meeting_at,
               l.office_visit_at, l.sale_type, l.loss_reason, l.price
        FROM leads l
        JOIN pipelines p ON p.id = l.pipeline_id
        JOIN pipeline_statuses s ON s.pipeline_id = l.pipeline_id AND s.status_id = l.status_id
        JOIN users u ON u.id = l.responsible_user_id
        WHERE l.id IN ({marks}) ORDER BY l.created_at""", ids)
    return [dict(r) for r in rows]


# ── Конверсия КЦ ──────────────────────────────────────────────────────────

def kc_rows(conn, start: date, end: date):
    return conn.execute(sql("kc_conversion"), period(start, end)).fetchall()


def kc_conversion(conn, start: date, end: date) -> dict:
    counts: dict[str, Counter] = defaultdict(Counter)
    notes = Counter()
    for r in kc_rows(conn, start, end):
        if r["category"] in KC_NOTES:
            notes[r["category"]] += 1
        else:
            counts[r["employee"]][r["category"]] += 1
    names = [r["name"] for r in conn.execute("SELECT name FROM users WHERE department = 'Call центр' ORDER BY name")]
    employees = [n for n in names if counts.get(n)] + ([UNKNOWN_KC] if counts.get(UNKNOWN_KC) else [])

    def row(name, c):
        values = {key: c.get(key, 0) for key, _ in KC_COLUMNS}
        return {"employee": name, **values, "lead_to_meeting": pct(values["met_direct"], values["interest"])}

    total = Counter()
    for c in counts.values():
        total.update(c)
    return {
        "columns": [{"key": k, "title": t} for k, t in KC_COLUMNS],
        "rows": [row(n, counts[n]) for n in employees],
        "total": row("Итого", total),
        "notes": [f"{n} {KC_NOTES[k]}" for k, n in notes.items()],
    }


def kc_with_previous(conn, start: date, end: date) -> dict:
    """Конверсия КЦ и тот же отчёт за предыдущий период такой же длины, для сравнения."""
    current = kc_conversion(conn, start, end)
    prev_start, prev_end = previous_period(start, end)
    prev = kc_conversion(conn, prev_start, prev_end)
    current["previous"] = {"start": str(prev_start), "end": str(prev_end), "total": prev["total"],
                           "rows": {r["employee"]: r for r in prev["rows"]}}
    return current


def kc_details(conn, start: date, end: date, category: str, employee: str | None) -> list[dict]:
    ids = [r["lead_id"] for r in kc_rows(conn, start, end)
           if r["category"] == category and (employee in (None, "Итого") or r["employee"] == employee)]
    return lead_details(conn, ids)


# ── Сделки на этапах ──────────────────────────────────────────────────────

def stage_rows(conn, start: date, end: date, all_open: bool, min_days: int):
    now = conn.execute("SELECT MAX(created_at) FROM events").fetchone()[0]
    rows = conn.execute(sql("deal_stages"), {**period(start, end), "all_open": int(all_open), "now": now}).fetchall()
    if min_days:
        rows = [r for r in rows if r["days_on_stage"] is not None and r["days_on_stage"] > min_days]
    return rows


def deal_stages(conn, start: date, end: date, all_open: bool = False, min_days: int = 0) -> dict:
    statuses = defaultdict(list)
    for r in conn.execute("SELECT * FROM pipeline_statuses ORDER BY pipeline_id, sort"):
        statuses[r["pipeline_id"]].append((r["status_id"], r["name"]))
    data = defaultdict(lambda: defaultdict(list))
    for r in stage_rows(conn, start, end, all_open, min_days):
        data[r["block"]][r["status_id"]].append(r)

    blocks = []
    for key, title, pipeline in BLOCKS:
        rows = []
        for status_id, name in statuses[pipeline]:
            if all_open and status_id in (142, 143):
                continue
            leads = data[key][status_id]
            days = [r["days_on_stage"] for r in leads if r["days_on_stage"] is not None]
            by_type = Counter(r["object_type"] for r in leads)
            row = {"status_id": status_id, "name": name, "total": len(leads),
                   "by_type": {t: by_type.get(t, 0) for t in OBJECT_TYPES},
                   "avg_days": round(sum(days) / len(days), 1) if days else None, "reasons": []}
            if status_id == 143:
                reasons = Counter(r["loss_reason"] or "Причина не указана" for r in leads)
                row["reasons"] = [{"name": n, "total": c,
                                   "by_type": {t: sum(1 for r in leads if (r["loss_reason"] or "Причина не указана") == n
                                                      and r["object_type"] == t) for t in OBJECT_TYPES}}
                                  for n, c in reasons.most_common()]
            rows.append(row)
        blocks.append({"key": key, "title": title, "total": sum(r["total"] for r in rows), "rows": rows})
    return {"object_types": OBJECT_TYPES, "blocks": blocks}


def stage_details(conn, start, end, all_open, min_days, block, status_id, object_type=None, reason=None):
    ids = [r["id"] for r in stage_rows(conn, start, end, all_open, min_days)
           if r["block"] == block and r["status_id"] == status_id
           and (object_type is None or r["object_type"] == object_type)
           and (reason is None or (r["loss_reason"] or "Причина не указана") == reason)]
    return lead_details(conn, ids)


# ── Ипотека в работе ──────────────────────────────────────────────────────

def mortgage(conn, start: date, end: date) -> dict:
    current = conn.execute(sql("mortgage_current")).fetchall()
    events = conn.execute(sql("mortgage_period"), period(start, end)).fetchall()
    # Колонки по ЖК появляются сами, когда в данных появляется новый ЖК
    complexes = sorted({r["complex"] for r in current} | {r["complex"] for r in events})

    def table(groups, labels, key_of):
        rows = []
        for key, title in labels:
            ids = groups.get(key, [])
            by = Counter(c for c, _ in ids)
            rows.append({"key": key, "name": title, "total": len(ids),
                         "by_complex": {c: by.get(c, 0) for c in complexes}})
        return rows

    stage_groups = defaultdict(list)
    for r in current:
        stage_groups[r["stage"]].append((r["complex"], r["id"]))
    event_groups = defaultdict(list)
    for r in events:
        event_groups[r["event"]].append((r["complex"], r["id"]))
    return {
        "complexes": complexes,
        "current": table(stage_groups, list(enumerate(MORTGAGE_STAGES)), None),
        "period": table(event_groups, MORTGAGE_EVENTS, None),
    }


def mortgage_details(conn, start, end, section: str, key: str, complex_name: str | None) -> list[dict]:
    if section == "current":
        rows = [r for r in conn.execute(sql("mortgage_current")) if str(r["stage"]) == key]
    else:
        rows = [r for r in conn.execute(sql("mortgage_period"), period(start, end)) if r["event"] == key]
    return lead_details(conn, [r["id"] for r in rows if complex_name in (None, r["complex"])])


# ── Дашборд ───────────────────────────────────────────────────────────────

def previous_period(start: date, end: date) -> tuple[date, date]:
    """Предыдущий период такой же длины, сразу перед выбранным."""
    length = (end - start).days + 1
    return start - timedelta(days=length), start - timedelta(days=1)


def dashboard(conn, start: date, end: date) -> dict:
    def summary(a, b):
        s = dict(conn.execute(sql("dashboard"), period(a, b)).fetchone())
        s["conversion"] = pct(s["won"], s["new_sales"])
        return s
    p = period(start, end)
    return {
        "summary": summary(start, end),
        "previous": summary(*previous_period(start, end)),
        "weekly": [dict(r) for r in conn.execute(sql("dashboard_weekly"), p)],
        "managers": [dict(r) for r in conn.execute(sql("dashboard_managers"), p)],
        "daily": [dict(r) for r in conn.execute(sql("dashboard_daily"), p)],
    }


# ── Объекты: Profitbase + amoCRM ──────────────────────────────────────────

STATUS_NAMES = {"free": "свободен", "booked": "бронь", "sold": "продан"}


def objects(conn, start: date, end: date, complex_name: str | None = None) -> dict:
    rows = conn.execute(sql("objects"), {"complex": complex_name}).fetchall()
    p = period(start, end)
    groups: dict[tuple, dict] = {}
    for r in rows:
        g = groups.setdefault((r["complex"], r["property_type"]), {
            "complex": r["complex"], "type": r["property_type"], "total": 0, "free": 0, "booked": 0, "sold": 0,
            "sold_area": 0.0, "revenue": 0, "sold_in_period": 0, "revenue_in_period": 0})
        g["total"] += 1
        g[r["crm_status"]] += 1
        if r["crm_status"] == "sold":
            g["sold_area"] += r["area"]
            g["revenue"] += r["price"] or 0
            if p["start"] <= r["closed_at"] < p["end"]:
                g["sold_in_period"] += 1
                g["revenue_in_period"] += r["price"] or 0
    table = []
    for g in groups.values():
        g["sold_area"] = round(g["sold_area"], 1)
        g["price_m2"] = round(g["revenue"] / g["sold_area"]) if g["sold_area"] else None
        g["sold_share"] = pct(g["sold"], g["total"])
        table.append(g)
    mismatches = [{"id": r["id"], "complex": r["complex"], "object": f"{r['liter']}, {r['number']}",
                   "type": r["property_type"], "pb": STATUS_NAMES[r["pb_status"]],
                   "crm": STATUS_NAMES[r["crm_status"]], "lead_id": r["lead_id"]}
                  for r in rows if r["pb_status"] != r["crm_status"]]
    return {"rows": table, "mismatches": mismatches,
            "complexes": [r[0] for r in conn.execute("SELECT DISTINCT complex FROM pb_properties ORDER BY complex")]}
