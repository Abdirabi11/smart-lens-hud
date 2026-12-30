from __future__ import annotations

import json

import pytest
from contract_examples import EXAMPLES, FIXTURE, build
from pydantic import TypeAdapter

from vision_api.schemas import ApiModel, ServerEvent


def test_python_json_matches_the_shared_fixture() -> None:
    assert build() == json.loads(FIXTURE.read_text())


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda e: type(e).__name__)
def test_json_round_trip(example: ApiModel) -> None:
    assert type(example).model_validate_json(example.model_dump_json()) == example


@pytest.mark.parametrize("name", ["FrameTelemetryEvent", "InspectionEvent", "ModeEvent"])
def test_server_events_are_told_apart_by_type(name: str) -> None:
    payload = json.loads(FIXTURE.read_text())["models"][name]
    event = TypeAdapter[ServerEvent](ServerEvent).validate_python(payload)
    assert type(event).__name__ == name
