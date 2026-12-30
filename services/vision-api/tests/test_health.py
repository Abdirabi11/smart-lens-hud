from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from vision_api.config import Settings
from vision_api.routes import health
from vision_api.schemas import HealthResponse


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = HealthResponse.model_validate_json(response.content)
    assert body.status == "ok"
    assert body.camera == "stopped"
    assert body.provider_state == "mock"
    assert body.cloud_consent is False
    assert body.rss_mb > 0


def test_health_is_degraded_above_the_memory_limit(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(health, "current_rss_mb", lambda: health.RSS_LIMIT_MB + 1)
    assert client.get("/health").json()["status"] == "degraded"


@pytest.mark.parametrize(
    ("provider", "consent", "expected"),
    [
        ("mock", False, "mock"),
        ("mock", True, "mock"),
        ("gemini", False, "no_consent"),
        ("gemini", True, "offline"),
        ("local_mlx", False, "offline"),
    ],
)
def test_provider_state(provider: str, consent: bool, expected: str) -> None:
    settings = Settings.model_validate({"vlm_provider": provider, "cloud_consent": consent})
    assert health.provider_state(settings) == expected
