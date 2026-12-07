"""FastAPI uygulama girişi.

Geliştirmede ön yüz Vite ile ayrı çalışır (`/api` istekleri buraya yönlendirilir).
`frontend/dist` derlenmişse tek komutla çalıştırmak için statik olarak da sunulur.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


def create_app() -> FastAPI:
    app = FastAPI(title="SameQ", version="0.1.0")
    app.include_router(router)

    if FRONTEND_DIST.is_dir():
        app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def spa(full_path: str):
            return FileResponse(FRONTEND_DIST / "index.html")

    return app


app = create_app()
