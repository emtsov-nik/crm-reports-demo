import os
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response

from . import excel, reports
from .generate import generate

ROOT = Path(__file__).parents[1]
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def create_app(db_path: str | None = None) -> FastAPI:
    path = Path(db_path or os.getenv("CRM_DB", "data/crm.db"))
    if not path.exists():
        generate(path)
    conn = reports.connect(path)
    first, last = reports.data_range(conn)
    app = FastAPI(title="Отчёты CRM: демо")

    def span(start: date | None, end: date | None) -> tuple[date, date]:
        start = max(start or last.replace(day=1), first)
        end = min(end or last, last)
        if start > end:
            raise HTTPException(422, "Начало периода позже конца")
        return start, end

    def xlsx(content: bytes, name: str) -> Response:
        return Response(content, media_type=XLSX, headers={"Content-Disposition": f'attachment; filename="{name}"'})

    @app.get("/api/meta")
    def meta():
        return {"first": first, "last": last}

    @app.get("/api/dashboard")
    def dashboard(start: date | None = None, end: date | None = None):
        return {"start": (s := span(start, end))[0], "end": s[1], **reports.dashboard(conn, *s)}

    @app.get("/api/kc")
    def kc(start: date | None = None, end: date | None = None):
        return reports.kc_with_previous(conn, *span(start, end))

    @app.get("/api/kc/details")
    def kc_details(category: str, employee: str | None = None, start: date | None = None, end: date | None = None):
        return reports.kc_details(conn, *span(start, end), category, employee)

    @app.get("/api/kc.xlsx")
    def kc_xlsx(start: date | None = None, end: date | None = None):
        s = span(start, end)
        return xlsx(excel.kc(reports.kc_conversion(conn, *s), *s), f"kc_{s[0]}_{s[1]}.xlsx")

    @app.get("/api/stages")
    def stages(start: date | None = None, end: date | None = None, all_open: bool = False, min_days: int = 0):
        return reports.deal_stages(conn, *span(start, end), all_open, min_days)

    @app.get("/api/stages/details")
    def stage_details(block: str, status_id: int, object_type: str | None = None, reason: str | None = None,
                      start: date | None = None, end: date | None = None, all_open: bool = False, min_days: int = 0):
        return reports.stage_details(conn, *span(start, end), all_open, min_days, block, status_id, object_type, reason)

    @app.get("/api/stages.xlsx")
    def stages_xlsx(start: date | None = None, end: date | None = None, all_open: bool = False, min_days: int = 0):
        s = span(start, end)
        return xlsx(excel.stages(reports.deal_stages(conn, *s, all_open, min_days), *s, all_open),
                    f"stages_{s[0]}_{s[1]}.xlsx")

    @app.get("/api/mortgage")
    def mortgage(start: date | None = None, end: date | None = None):
        return reports.mortgage(conn, *span(start, end))

    @app.get("/api/mortgage/details")
    def mortgage_details(section: str, key: str, complex: str | None = None,
                         start: date | None = None, end: date | None = None):
        return reports.mortgage_details(conn, *span(start, end), section, key, complex)

    @app.get("/api/mortgage.xlsx")
    def mortgage_xlsx(start: date | None = None, end: date | None = None):
        s = span(start, end)
        return xlsx(excel.mortgage(reports.mortgage(conn, *s), *s), f"mortgage_{s[0]}_{s[1]}.xlsx")

    @app.get("/api/objects")
    def objects(start: date | None = None, end: date | None = None, complex: str | None = None):
        return reports.objects(conn, *span(start, end), complex or None)

    @app.get("/api/objects.xlsx")
    def objects_xlsx(start: date | None = None, end: date | None = None, complex: str | None = None):
        s = span(start, end)
        return xlsx(excel.objects(reports.objects(conn, *s, complex or None), *s), f"objects_{s[0]}_{s[1]}.xlsx")

    dist = ROOT / "frontend" / "dist"

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        """Отдаёт собранный интерфейс. Любой адрес страницы открывает index.html."""
        if path.startswith("api/"):
            raise HTTPException(404)
        file = (dist / path).resolve()
        if path and file.is_file() and dist.resolve() in file.parents:
            return FileResponse(file)
        if not (dist / "index.html").exists():
            raise HTTPException(503, "Интерфейс не собран: выполните npm run build в папке frontend")
        return FileResponse(dist / "index.html")

    return app
