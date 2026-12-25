from datetime import date
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app import reports
from app.generate import generate
from app.main import create_app

DEC = (date(2026, 12, 1), date(2026, 12, 24))


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    path = tmp_path_factory.mktemp("data") / "crm.db"
    generate(path)
    return path


@pytest.fixture(scope="module")
def conn(db):
    return reports.connect(db)


def test_generation_is_repeatable(tmp_path, db):
    assert generate(tmp_path / "again.db") == len(reports.connect(db).execute("SELECT id FROM leads").fetchall())


def test_kc_totals_match_rows_and_details(conn):
    r = reports.kc_conversion(conn, *DEC)
    for col in r["columns"]:
        key = col["key"]
        assert r["total"][key] == sum(row[key] for row in r["rows"])
        assert len(reports.kc_details(conn, *DEC, key, None)) == r["total"][key]
    first = r["rows"][0]
    assert len(reports.kc_details(conn, *DEC, "leads", first["employee"])) == first["leads"]


def test_kc_logic(conn):
    r = reports.kc_conversion(conn, *DEC)["total"]
    assert r["interest"] <= r["leads"]
    assert r["handed_meeting"] + r["handed_no_meeting"] <= r["interest"]
    assert r["lead_to_meeting"] == round(100 * r["met_direct"] / r["interest"], 1)


def test_deal_stages_cover_every_created_lead(conn):
    created = conn.execute(
        "SELECT COUNT(*) FROM leads WHERE pipeline_id IN (10, 20) AND created_at >= '2026-12-01' AND created_at < '2026-12-25'"
    ).fetchone()[0]
    d = reports.deal_stages(conn, *DEC)
    assert sum(b["total"] for b in d["blocks"]) == created
    lost = next(r for r in d["blocks"][0]["rows"] if r["status_id"] == 143)
    assert sum(x["total"] for x in lost["reasons"]) == lost["total"]
    for block in d["blocks"]:
        for row in block["rows"]:
            assert sum(row["by_type"].values()) == row["total"]


def test_stage_filters(conn):
    open_all = reports.deal_stages(conn, *DEC, all_open=True)
    assert all(r["status_id"] not in (142, 143) for b in open_all["blocks"] for r in b["rows"])
    old = reports.deal_stages(conn, *DEC, all_open=True, min_days=30)
    rows = [r for b in old["blocks"] for r in b["rows"] if r["avg_days"] is not None]
    assert rows and all(r["avg_days"] > 30 for r in rows)


def test_mortgage_stage_follows_dates(conn):
    m = reports.mortgage(conn, *DEC)
    assert m["complexes"] and all(sum(r["by_complex"].values()) == r["total"] for r in m["current"] + m["period"])
    signed = reports.mortgage_details(conn, *DEC, "current", "4", None)
    ids = [x["id"] for x in signed]
    for lead in conn.execute(f"SELECT * FROM leads WHERE id IN ({','.join(map(str, ids))})"):
        assert lead["deal_signed_at"] and not lead["submitted_at"]


def test_objects_join_profitbase_and_crm(conn):
    o = reports.objects(conn, *DEC)
    total = conn.execute("SELECT COUNT(*) FROM pb_properties").fetchone()[0]
    assert sum(g["total"] for g in o["rows"]) == total
    assert all(g["free"] + g["booked"] + g["sold"] == g["total"] for g in o["rows"])
    assert o["mismatches"] and all(m["pb"] != m["crm"] for m in o["mismatches"])
    one = reports.objects(conn, *DEC, o["complexes"][0])
    assert {g["complex"] for g in one["rows"]} == {o["complexes"][0]}


def test_api_and_excel(db):
    client = TestClient(create_app(str(db)))
    assert client.get("/api/meta").json() == {"first": "2026-09-01", "last": "2026-12-24"}
    assert client.get("/api/kc", params={"start": "2026-12-10", "end": "2026-12-01"}).status_code == 422
    for name, sheets in [("kc", ["Конверсия КЦ"]), ("stages", ["Лиды КЦ", "Целевые лиды продаж", "Созданные МОП"]),
                         ("mortgage", ["В работе", "За период"]), ("objects", ["Объекты", "Расхождения"])]:
        res = client.get(f"/api/{name}.xlsx", params={"start": "2026-12-01", "end": "2026-12-24"})
        assert res.status_code == 200
        assert load_workbook(BytesIO(res.content)).sheetnames == sheets
    assert client.get("/api/kc/details", params={"category": "basket"}).status_code == 200
    page = client.get("/deal-stages")
    assert page.status_code == 200 and '<div id="root">' in page.text
    assert client.get("/api/unknown").status_code == 404


def test_previous_period_comparison(conn):
    k = reports.kc_with_previous(conn, *DEC)
    assert k["previous"]["start"] == "2026-11-07" and k["previous"]["end"] == "2026-11-30"
    assert k["previous"]["total"] == reports.kc_conversion(conn, date(2026, 11, 7), date(2026, 11, 30))["total"]
    d = reports.dashboard(conn, *DEC)
    assert d["previous"]["won"] > 0
    assert sum(w["revenue"] for w in d["weekly"]) == d["summary"]["revenue"]
