from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi import FastAPI, Request, WebSocket
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from monitoring_dashboard.services import DashboardSettings, build_lob_snapshot, build_main_snapshot, load_plugins
from monitoring_engine.state_store import StateStore


def create_app(settings: DashboardSettings | None = None) -> FastAPI:
    cfg = settings or DashboardSettings()
    app = FastAPI(title="Automation Monitoring Dashboard")
    templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
    app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "static")), name="static")

    store = StateStore(cfg.db_path)
    plugins = load_plugins(cfg.data_root)

    @app.get("/", response_class=HTMLResponse)
    async def main_page(request: Request) -> HTMLResponse:
        return templates.TemplateResponse("index.html", {"request": request, "plugins": sorted(plugins)})

    @app.get("/lob/{lob_name}", response_class=HTMLResponse)
    async def lob_page(request: Request, lob_name: str) -> HTMLResponse:
        lob = lob_name.lower()
        if lob not in plugins:
            return HTMLResponse("LOB not found", status_code=404)
        return templates.TemplateResponse("lob.html", {"request": request, "lob": lob})

    @app.get("/api/lobs")
    async def list_lobs() -> JSONResponse:
        return JSONResponse(sorted(plugins))

    @app.get("/api/search")
    async def search(q: str = "") -> JSONResponse:
        if not q:
            return JSONResponse([])
        return JSONResponse(store.search(q))

    @app.get("/api/snapshot")
    async def snapshot() -> JSONResponse:
        return JSONResponse(build_main_snapshot(store, plugins))

    @app.get("/api/lob/{lob_name}/snapshot")
    async def lob_snapshot(lob_name: str) -> JSONResponse:
        lob = lob_name.lower()
        if lob not in plugins:
            return JSONResponse({"error": "LOB not found"}, status_code=404)
        return JSONResponse(build_lob_snapshot(store, plugins[lob]))

    @app.websocket("/ws/dashboard")
    async def dashboard_ws(websocket: WebSocket) -> None:
        await websocket.accept()
        try:
            while True:
                await websocket.send_json(build_main_snapshot(store, plugins))
                await asyncio.sleep(2)
        except Exception:
            await websocket.close()

    @app.websocket("/ws/lob/{lob_name}")
    async def lob_ws(websocket: WebSocket, lob_name: str) -> None:
        lob = lob_name.lower()
        await websocket.accept()
        if lob not in plugins:
            await websocket.send_json({"error": "LOB not found"})
            await websocket.close()
            return
        try:
            while True:
                await websocket.send_json(build_lob_snapshot(store, plugins[lob]))
                await asyncio.sleep(2)
        except Exception:
            await websocket.close()

    return app


app = create_app()
