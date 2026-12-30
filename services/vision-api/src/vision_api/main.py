from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from vision_api.config import Settings, get_settings
from vision_api.routes import health
from vision_api.security import ALLOWED_ORIGINS, LocalOnlyMiddleware


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="Smart Lens HUD")
    app.state.settings = settings or get_settings()
    app.include_router(health.router)

    # CORS lets the HUD on port 3000 read responses. It is not the security check.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    # Added last, so it runs first.
    app.add_middleware(LocalOnlyMiddleware)
    return app


app = create_app()
