from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from vision_api.config import REPO_ROOT, Settings


def test_defaults_are_private() -> None:
    settings = Settings()
    assert settings.cloud_consent is False
    assert settings.vlm_provider == "mock"
    assert settings.gemini_api_key is None


def test_environment_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SMART_LENS_CLOUD_CONSENT", "true")
    monkeypatch.setenv("SMART_LENS_VLM_PROVIDER", "gemini")
    settings = Settings()
    assert settings.cloud_consent is True
    assert settings.vlm_provider == "gemini"


def test_key_is_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "not-a-real-key")
    settings = Settings()
    assert settings.gemini_api_key is not None
    assert settings.gemini_api_key.get_secret_value() == "not-a-real-key"
    assert "not-a-real-key" not in repr(settings)
    assert "not-a-real-key" not in settings.model_dump_json()


def test_unknown_provider_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SMART_LENS_VLM_PROVIDER", "other")
    with pytest.raises(ValidationError):
        Settings()


def test_env_example_has_no_values_and_gives_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    example: Path = REPO_ROOT / ".env.example"
    lines = [line for line in example.read_text().splitlines() if line and line[0] != "#"]
    assert lines
    assert all(line.endswith("=") for line in lines)
    monkeypatch.setitem(Settings.model_config, "env_file", example)
    settings = Settings()
    assert settings.vlm_provider == "mock"
    assert settings.cloud_consent is False
    assert settings.gemini_api_key is None
