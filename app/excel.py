"""Выгрузка в Excel: та же таблица, что на экране, с оформлением."""
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HEAD = PatternFill("solid", fgColor="DCE8F5")
GROUP = PatternFill("solid", fgColor="F1F4F8")
TOTAL = PatternFill("solid", fgColor="E8EDF3")
THIN = Border(bottom=Side(style="thin", color="C9D3DE"))


def build(sheets: list[dict]) -> bytes:
    """sheets: [{title, header, columns, rows: [{cells, style}]}]"""
    wb = Workbook()
    wb.remove(wb.active)
    for spec in sheets:
        ws = wb.create_sheet(spec["title"][:31])
        ws.append([spec["header"]])
        ws["A1"].font = Font(bold=True, size=13)
        ws.append([])
        ws.append(spec["columns"])
        for cell in ws[3]:
            cell.font, cell.fill = Font(bold=True), HEAD
            cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        ws.row_dimensions[3].height = 44
        for row in spec["rows"]:
            ws.append(row["cells"])
            style = row.get("style")
            for cell in ws[ws.max_row]:
                cell.border = THIN
                if style == "total":
                    cell.font, cell.fill = Font(bold=True), TOTAL
                elif style == "group":
                    cell.font, cell.fill = Font(bold=True), GROUP
                elif style == "sub":
                    cell.font = Font(color="5B6B7C")
                if isinstance(cell.value, float):
                    cell.number_format = "0.0"
        ws.column_dimensions["A"].width = 34
        for i in range(2, len(spec["columns"]) + 1):
            ws.column_dimensions[get_column_letter(i)].width = 15
        ws.freeze_panes = "B4"
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def kc(report, start, end) -> bytes:
    cols = [t for _, t in [(k["key"], k["title"]) for k in report["columns"]]]
    keys = [c["key"] for c in report["columns"]]

    def cells(r):
        return [r["employee"], *[r[k] for k in keys], r["lead_to_meeting"]]
    rows = [{"cells": cells(r)} for r in report["rows"]] + [{"cells": cells(report["total"]), "style": "total"}]
    return build([{"title": "Конверсия КЦ", "header": f"Конверсия КЦ за {start} – {end}",
                   "columns": ["Сотрудник", *cols, "Лид → встреча, %"], "rows": rows}])


def stages(report, start, end, all_open) -> bytes:
    types = report["object_types"]
    sheets = []
    for block in report["blocks"]:
        rows = []
        for r in block["rows"]:
            rows.append({"cells": [r["name"], r["total"], *[r["by_type"][t] for t in types], r["avg_days"]]})
            for reason in r["reasons"]:
                rows.append({"cells": [f"   {reason['name']}", reason["total"], *[reason["by_type"][t] for t in types], None],
                             "style": "sub"})
        rows.append({"cells": ["Итого", block["total"], *[sum(r["by_type"][t] for r in block["rows"]) for t in types], None],
                     "style": "total"})
        sheets.append({"title": block["title"],
                       "header": f"{block['title']}: " + ("все сделки в работе" if all_open else f"созданы {start} – {end}"),
                       "columns": ["Этап", "Всего", *types, "Среднее дней на этапе"], "rows": rows})
    return build(sheets)


def mortgage(report, start, end) -> bytes:
    cx = report["complexes"]

    def section(rows):
        out = [{"cells": [r["name"], *[r["by_complex"][c] for c in cx], r["total"]]} for r in rows]
        out.append({"cells": ["Итого", *[sum(r["by_complex"][c] for r in rows) for c in cx], sum(r["total"] for r in rows)],
                    "style": "total"})
        return out
    return build([
        {"title": "В работе", "header": "Ипотека в работе: текущие этапы", "columns": ["Этап", *cx, "Итого"],
         "rows": section(report["current"])},
        {"title": "За период", "header": f"Ипотека: события за {start} – {end}", "columns": ["Событие", *cx, "Итого"],
         "rows": section(report["period"])},
    ])


def objects(report, start, end) -> bytes:
    rows, current = [], None
    for g in report["rows"]:
        if g["complex"] != current:
            current = g["complex"]
            rows.append({"cells": [current], "style": "group"})
        rows.append({"cells": [f"   {g['type']}", g["total"], g["free"], g["booked"], g["sold"], g["sold_share"],
                               g["sold_area"], g["revenue"], g["price_m2"], g["sold_in_period"], g["revenue_in_period"]]})
    total = lambda k: sum(g[k] for g in report["rows"])  # noqa: E731
    rows.append({"cells": ["Итого", total("total"), total("free"), total("booked"), total("sold"),
                           round(100 * total("sold") / total("total"), 1) if total("total") else None,
                           round(total("sold_area"), 1), total("revenue"), None, total("sold_in_period"),
                           total("revenue_in_period")], "style": "total"})
    return build([
        {"title": "Объекты", "header": f"Объекты по данным Profitbase и amoCRM, продажи за {start} – {end}",
         "columns": ["ЖК / тип", "Всего", "Свободно", "Бронь", "Продано", "Продано, %", "Продано, м²",
                     "Выручка, ₽", "Цена м², ₽", "Продано за период", "Выручка за период, ₽"], "rows": rows},
        {"title": "Расхождения", "header": "Статус объекта в Profitbase не совпадает со сделкой в amoCRM",
         "columns": ["ЖК", "Объект", "Тип", "Profitbase", "amoCRM", "Сделка"],
         "rows": [{"cells": [m["complex"], m["object"], m["type"], m["pb"], m["crm"], m["lead_id"]]}
                  for m in report["mismatches"]]},
    ])
