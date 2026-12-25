"""
Генератор выдуманных данных CRM застройщика: колл-центр, отдел продаж и ипотека.

Люди, ЖК и сделки вымышлены. Данные одинаковые при каждом запуске.
"""
import random
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

SQL_DIR = Path(__file__).parent / "sql"
START = date(2026, 9, 1)
NOW = datetime(2026, 12, 24, 19, 0)
CONFIRM_FIELD_SINCE = datetime(2026, 11, 17)  # поле «Встреча подтверждена?» завели позже остальных

PIPELINES = {10: "Call Центр", 20: "Продажи", 30: "Ипотека"}
STATUSES = [
    (10, 101, "Новый лид", 1), (10, 102, "Взят в работу", 2), (10, 103, "Потребность выявлена", 3),
    (10, 104, "Подтвердить встречу", 4), (10, 105, "Отложенный интерес", 5),
    (10, 142, "Передан в ОП", 90), (10, 143, "Закрыто и не реализовано", 99),
    (20, 201, "Квал. лид", 1), (20, 202, "Встреча назначена", 2), (20, 203, "Клиент пришёл в офис", 3),
    (20, 204, "Принимают решение", 4), (20, 205, "Бронь", 5), (20, 206, "Договор", 6),
    (20, 142, "Успешно реализовано", 90), (20, 143, "Закрыто и не реализовано", 99),
    (30, 301, "В работе", 1), (30, 142, "Успешно реализовано", 90), (30, 143, "Закрыто и не реализовано", 99),
]
KC_USERS = {1: ("Анна Тестова", 1.15), 2: ("Борис Пробный", 0.9), 3: ("Вера Образцова", 1.05),
            4: ("Глеб Макетов", 0.75), 5: ("Дина Шаблонова", 1.0)}
SALES_USERS = {11: ("Егор Демидов", "ОП-1"), 12: ("Жанна Примерова", "ОП-1"), 13: ("Захар Тестов", "ОП-1"),
               14: ("Ирина Образцова", "ОП-2"), 15: ("Кирилл Макетов", "ОП-2"), 16: ("Лада Пробная", "ОП-2")}
COMPLEXES = ["ЖК «Северный пример»", "ЖК «Тестовая набережная»", "ЖК «Демо-парк»", "ЖК «Новый макет»"]
OBJECT_TYPES = ["Квартира"] * 17 + ["Кладовая", "Паркинг", "Коммерция"]


class Builder:
    def __init__(self, seed: int):
        self.rnd = random.Random(seed)
        self.leads: list[dict] = []
        self.events: list[tuple] = []
        self.contacts = 0
        self.properties = self.build_properties()

    def build_properties(self) -> list[dict]:
        """Шахматка: по каждому ЖК квартиры, кладовые, парковки и коммерция."""
        r, out = self.rnd, []
        for complex_name in COMPLEXES:
            for liter in (1, 2):
                for i in range(1, 121):
                    rooms = r.choice([0, 1, 1, 2, 2, 3])
                    area = round({0: r.uniform(22, 29), 1: r.uniform(34, 45), 2: r.uniform(52, 68), 3: r.uniform(74, 95)}[rooms], 1)
                    out.append({"complex": complex_name, "liter": f"Литер {liter}", "number": f"кв. {i}",
                                "property_type": "Квартира", "rooms": rooms, "area": area,
                                "base_price": int(area * r.uniform(98_000, 135_000) // 10_000 * 10_000)})
                for kind, count, size, price in [("Кладовая", 20, (3, 7), (90_000, 120_000)),
                                                 ("Паркинг", 25, (13, 18), (60_000, 80_000)),
                                                 ("Коммерция", 6, (45, 140), (140_000, 190_000))]:
                    for i in range(1, count + 1):
                        area = round(r.uniform(*size), 1)
                        out.append({"complex": complex_name, "liter": f"Литер {liter}", "number": f"{kind[:3].lower()}. {i}",
                                    "property_type": kind, "rooms": None, "area": area,
                                    "base_price": int(area * r.uniform(*price) // 10_000 * 10_000)})
        for i, p in enumerate(out, 1):
            p.update(id=i, lead=None)
        return out

    def reserve_property(self, lead: dict):
        """При брони сделка получает «ID Помещения» свободного объекта того же ЖК и типа."""
        kind = lead["object_type"] or "Квартира"
        free = [p for p in self.properties if p["lead"] is None and p["complex"] == lead["complex"]
                and p["property_type"] == kind]
        if free:
            prop = self.rnd.choice(free)
            prop["lead"] = lead
            lead["property_id"] = prop["id"]
            lead["object_type"] = kind

    def ts(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")

    def lead(self, created: datetime, pipeline: int, status: int, user: int, **fields) -> dict:
        lead = {"id": len(self.leads) + 1, "pipeline_id": pipeline, "status_id": status,
                "responsible_user_id": user, "created_at": self.ts(created), **fields}
        if "contact_id" not in lead:
            self.contacts += 1
            lead["contact_id"] = self.contacts
        self.leads.append(lead)
        self.events.append((lead["id"], self.ts(created), pipeline, status, None, None))
        return lead

    def move(self, lead: dict, when: datetime, status: int, reason: str | None = None) -> bool:
        """Перевести сделку на этап. Ничего не делает, если момент ещё не наступил."""
        if when > NOW:
            return False
        self.events.append((lead["id"], self.ts(when), lead["pipeline_id"], status,
                            lead["pipeline_id"], lead["status_id"]))
        lead["status_id"] = status
        if status in (142, 143):
            lead["closed_at"] = self.ts(when)
        if reason:
            lead["loss_reason"] = reason
        return True

    def hours(self, low: float, high: float) -> timedelta:
        return timedelta(hours=self.rnd.uniform(low, high))

    def work_time(self, day: date) -> datetime:
        return datetime.combine(day, datetime.min.time()) + timedelta(minutes=self.rnd.uniform(9 * 60, 20 * 60))

    # ── Колл-центр ────────────────────────────────────────────────────────
    def kc_lead(self, day: date):
        r = self.rnd
        user = r.choice(list(KC_USERS))
        skill = KC_USERS[user][1]
        t = self.work_time(day)
        lead = self.lead(t, 10, 101, user, complex=r.choice(COMPLEXES),
                         object_type=r.choice(OBJECT_TYPES) if r.random() < 0.35 else None)
        t += self.hours(0.1, 4)
        if r.random() > 0.8:
            self.move(lead, t + self.hours(24, 72), 143, "Не дозвонились")
            return
        if not self.move(lead, t, 102):
            return
        t += self.hours(0.5, 48)
        if r.random() > 0.5 * skill:
            if r.random() < 0.6:
                self.move(lead, t, 143, r.choice(["Не целевой", "Неактуально"]))
            return
        if not self.move(lead, t, 103):
            return
        if lead["object_type"] is None and r.random() < 0.5:
            lead["object_type"] = r.choice(OBJECT_TYPES)
        if r.random() < 0.4:
            t += self.hours(1, 12)
            if not self.move(lead, t, 104):
                return
        t += self.hours(12, 120)
        roll = r.random()
        if roll < 0.6 * skill:
            if t > NOW:
                return
            if r.random() < 0.88:
                lead["meeting_at"] = self.ts(datetime.combine((t + self.hours(24, 140)).date(), datetime.min.time())
                                             + timedelta(hours=r.choice([10, 11, 12, 14, 15, 16, 17])))
            if t >= CONFIRM_FIELD_SINCE and lead.get("meeting_at"):
                lead["meeting_confirmed"] = int(r.random() < 0.8)
            self.move(lead, t, 142)
            self.sales_lead(t, kc=lead)
        elif roll < 0.85:
            self.move(lead, t, 105)
        else:
            self.move(lead, t, 143, r.choice(["Дорого", "Купил у конкурента", "Неактуально"]))

    # ── Отдел продаж ──────────────────────────────────────────────────────
    def sales_lead(self, created: datetime, kc: dict | None = None):
        r = self.rnd
        user = r.choice(list(SALES_USERS))
        if kc:
            kc_name = KC_USERS[kc["responsible_user_id"]][0] if r.random() < 0.95 else None
            lead = self.lead(created, 20, 202, user, contact_id=kc["contact_id"], from_kc=1, target_lead=1,
                             kc_responsible=kc_name, complex=kc["complex"],
                             object_type=kc["object_type"] or (r.choice(OBJECT_TYPES) if r.random() < 0.7 else None))
            meeting = datetime.fromisoformat(kc["meeting_at"]) if kc.get("meeting_at") else created + self.hours(24, 72)
            visit_chance = 0.35 if kc.get("meeting_confirmed") == 0 else 0.72
        else:
            lead = self.lead(created, 20, 201, user, target_lead=1 if r.random() < 0.5 else None,
                             complex=r.choice(COMPLEXES),
                             object_type=r.choice(OBJECT_TYPES) if r.random() < 0.8 else None)
            meeting = created + self.hours(24, 120)
            if r.random() < 0.35:
                self.move(lead, created + self.hours(24, 200), 143, r.choice(["Не целевой", "Неактуально"]))
                return
            if not self.move(lead, created + self.hours(2, 24), 202):
                return
            visit_chance = 0.6

        if r.random() > visit_chance:
            self.move(lead, meeting + self.hours(20, 30), 143, "Не пришёл на встречу")
            return
        if not self.move(lead, meeting, 203):
            return
        lead["office_visit_at"] = self.ts(meeting)
        roll = r.random()
        lead["sale_type"] = "Без агентства" if roll < 0.78 else "Другие агентства" if roll < 0.95 else None
        t = meeting + self.hours(24, 120)
        if not self.move(lead, t, 204):
            return
        if r.random() > 0.55:
            self.move(lead, t + self.hours(48, 400), 143, r.choice(["Дорого", "Купил у конкурента", "Передумал"]))
            return
        t += self.hours(48, 240)
        if not self.move(lead, t, 205):
            return
        self.reserve_property(lead)
        mortgage = r.random() < 0.55
        if mortgage:
            self.mortgage_lead(t, lead)
        t += self.hours(72, 240)
        if not self.move(lead, t, 206):
            return
        prop = self.properties[lead["property_id"] - 1] if lead.get("property_id") else None
        base = prop["base_price"] if prop else r.randrange(3_500_000, 12_500_000, 10_000)
        lead["price"] = int(base * r.uniform(0.96, 1.02) // 10_000 * 10_000)
        self.move(lead, t + self.hours(120, 480), 142)

    def mortgage_lead(self, created: datetime, sale: dict):
        r = self.rnd
        lead = self.lead(created, 30, 301, sale["responsible_user_id"], contact_id=sale["contact_id"],
                         complex=sale["complex"], object_type=sale["object_type"])
        t = created
        for field, (low, high) in [("application_at", (2, 72)), ("bank_approved_at", (48, 200)),
                                   ("object_approved_at", (72, 240)), ("deal_signed_at", (48, 240)),
                                   ("submitted_at", (24, 120)), ("registered_at", (120, 290))]:
            t += self.hours(low, high)
            if t > NOW or (field == "bank_approved_at" and r.random() < 0.12):
                return
            lead[field] = self.ts(t)
        self.move(lead, t, 142)


def generate(path: Path, seed: int = 7) -> int:
    b = Builder(seed)
    day = START
    while day <= NOW.date():
        weekend = day.weekday() >= 5
        for _ in range(max(0, int(b.rnd.gauss(11 if weekend else 22, 4)))):
            b.kc_lead(day)
        for _ in range(max(0, int(b.rnd.gauss(3 if weekend else 7, 2)))):
            b.sales_lead(b.work_time(day))
        day += timedelta(days=1)
    b.leads = [lead for lead in b.leads if lead["created_at"] <= b.ts(NOW)]
    keep = {lead["id"] for lead in b.leads}

    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    conn = sqlite3.connect(path)
    conn.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
    conn.executemany("INSERT INTO pipelines VALUES (?, ?)", PIPELINES.items())
    conn.executemany("INSERT INTO pipeline_statuses VALUES (?, ?, ?, ?)", STATUSES)
    users = [(i, n, "Call центр") for i, (n, _) in KC_USERS.items()]
    users += [(i, n, d) for i, (n, d) in SALES_USERS.items()]
    conn.executemany("INSERT INTO users VALUES (?, ?, ?)", users)
    pb_rows = []
    for p in b.properties:
        lead = p["lead"] if p["lead"] and p["lead"]["id"] in keep else None
        status = "free" if lead is None else "sold" if lead["status_id"] == 142 else "booked"
        # Пара намеренных расхождений, как в жизни: в Profitbase статус не обновили
        roll = b.rnd.random()
        if status == "sold" and roll < 0.04:
            status = "booked"
        elif status == "free" and roll < 0.01:
            status = "booked"
        pb_rows.append((p["id"], p["complex"], p["liter"], p["number"], p["property_type"], p["rooms"],
                        p["area"], p["base_price"], status))
    conn.executemany("INSERT INTO pb_properties VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", pb_rows)
    columns = ["id", "pipeline_id", "status_id", "responsible_user_id", "contact_id", "created_at", "closed_at",
               "price", "object_type", "complex", "property_id", "sale_type", "loss_reason", "target_lead", "from_kc",
               "kc_responsible", "meeting_at", "meeting_confirmed", "office_visit_at", "application_at",
               "bank_approved_at", "object_approved_at", "deal_signed_at", "submitted_at", "registered_at"]
    conn.executemany(f"INSERT INTO leads ({', '.join(columns)}) VALUES ({', '.join('?' * len(columns))})",
                     [[lead.get(c, 0 if c == "from_kc" else None) for c in columns] for lead in b.leads])
    conn.executemany("INSERT INTO events (lead_id, created_at, pipeline_id, status_id, from_pipeline_id,"
                     " from_status_id) VALUES (?, ?, ?, ?, ?, ?)", [e for e in b.events if e[0] in keep])
    conn.commit()
    conn.close()
    return len(b.leads)


if __name__ == "__main__":
    import sys
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "data/crm.db")
    print(f"Создано сделок: {generate(target)} в {target}")
