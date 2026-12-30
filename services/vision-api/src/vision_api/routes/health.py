from __future__ import annotations

import psutil
from fastapi import APIRouter, Request

from vision_api.config import Settings
from vision_api.schemas import HealthResponse, ProviderState

RSS_LIMIT_MB = 2048.0

router = APIRouter()


def provider_state(settings: Settings) -> ProviderState:
    if settings.vlm_provider == "mock":
        return "mock"
    if settings.vlm_provider == "gemini" and not settings.cloud_consent:
        return "no_consent"
    # Phase 4 adds the real providers. Until then neither can answer.
    return "offline"


def current_rss_mb() -> float:
    rss_bytes: int = psutil.Process().memory_info().rss
    return rss_bytes / 1024**2


@router.get("/health")
def health(request: Request) -> HealthResponse:
    settings: Settings = request.app.state.settings
    rss_mb = current_rss_mb()
    return HealthResponse(
        status="degraded" if rss_mb > RSS_LIMIT_MB else "ok",
        camera="stopped",
        active_model=None,
        device="cpu",
        provider_state=provider_state(settings),
        cloud_consent=settings.cloud_consent,
        guide_chunks=0,
        rss_mb=round(rss_mb, 1),
        requests_left_today=None,
    )
