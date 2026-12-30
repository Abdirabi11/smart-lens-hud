from __future__ import annotations

from typing import Any

import pytest
from contract_examples import CARE_CITATION, CITATION, EXAMPLES, INSPECTION
from pydantic import TypeAdapter, ValidationError

from vision_api.schemas import (
    NOT_IN_GUIDE,
    ApiModel,
    AskDraft,
    AskObjectRequest,
    AskObjectResponse,
    Citation,
    ClassName,
    DetectionBox,
    FrameTelemetryEvent,
    GuideSection,
    MaterialInspectionResult,
    Mode,
    ModeSwitchRequest,
    ServerEvent,
    VlmExtraction,
)

BOX: dict[str, Any] = {
    "track_id": 1,
    "class_name": "mug",
    "confidence": 0.5,
    "xyxy": (0.1, 0.1, 0.2, 0.2),
}
EXTRACTION: dict[str, Any] = {
    "object_name": "mug",
    "likely_material": "ceramic",
    "material_category": "ceramic",
    "confidence": "high",
    "visual_clues": ["glossy glaze"],
    "instruction_like_text_seen": False,
}
FRAME: dict[str, Any] = next(e for e in EXAMPLES if isinstance(e, FrameTelemetryEvent)).model_dump()


def cite(section: GuideSection) -> Citation:
    return CITATION.model_copy(update={"section": section})


def inspection(**changes: Any) -> MaterialInspectionResult:  # noqa: ANN401
    return MaterialInspectionResult.model_validate(INSPECTION.model_dump() | changes)


# DetectionBox.corners_are_ordered


@pytest.mark.parametrize("xyxy", [(0, 0, 1, 1), (0.1, 0.2, 0.11, 0.21)])
def test_box_accepts_ordered_corners(xyxy: tuple[float, ...]) -> None:
    assert DetectionBox.model_validate(BOX | {"xyxy": xyxy}).xyxy == xyxy


@pytest.mark.parametrize(
    "xyxy", [(0.5, 0.1, 0.4, 0.2), (0.1, 0.5, 0.2, 0.4), (0.1, 0.1, 0.1, 0.2), (0.1, 0.1, 0.2, 0.1)]
)
def test_box_rejects_unordered_corners(xyxy: tuple[float, ...]) -> None:
    with pytest.raises(ValidationError, match="xyxy must satisfy"):
        DetectionBox.model_validate(BOX | {"xyxy": xyxy})


@pytest.mark.parametrize(
    "change",
    [
        {"xyxy": (-0.1, 0.1, 0.2, 0.2)},
        {"xyxy": (0.1, 0.1, 1.1, 0.2)},
        {"xyxy": (0.1, 0.1, 0.2)},
        {"confidence": 1.01},
        {"confidence": float("nan")},
        {"mask_polygon": [(0.1, 0.1)] * 65},
        {"inspection_status": "done"},
    ],
)
def test_box_rejects_out_of_range_values(change: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        DetectionBox.model_validate(BOX | change)


def test_box_accepts_the_largest_mask_and_a_missing_track() -> None:
    box = DetectionBox.model_validate(BOX | {"track_id": None, "mask_polygon": [(0.1, 0.1)] * 64})
    assert box.track_id is None


# MaterialInspectionResult.guide_claims_need_citations


@pytest.mark.parametrize(
    "section",
    [
        GuideSection.HEAT_SAFETY,
        GuideSection.CLEANING,
        GuideSection.RECYCLING,
        GuideSection.HAZARDS,
    ],
)
def test_care_note_accepts_each_care_section(section: GuideSection) -> None:
    result = inspection(verification_clue=NOT_IN_GUIDE, citations=[cite(section)])
    assert result.citations[0].section is section


@pytest.mark.parametrize(
    "citations", [[], [cite(GuideSection.VERIFICATION)], [cite(GuideSection.VISUAL_CUES)]]
)
def test_care_note_needs_a_care_citation(citations: list[Citation]) -> None:
    with pytest.raises(ValidationError, match="safety_or_care_note needs"):
        inspection(verification_clue=NOT_IN_GUIDE, citations=citations)


def test_verification_clue_accepts_a_verification_citation() -> None:
    result = inspection(safety_or_care_note=NOT_IN_GUIDE, citations=[CITATION])
    assert result.verification_clue == CITATION.quote


@pytest.mark.parametrize("citations", [[], [CARE_CITATION]])
def test_verification_clue_needs_a_verification_citation(citations: list[Citation]) -> None:
    with pytest.raises(ValidationError, match="verification_clue needs"):
        inspection(safety_or_care_note=NOT_IN_GUIDE, citations=citations)


def test_no_guide_claims_need_no_citations() -> None:
    result = inspection(
        verification_clue=NOT_IN_GUIDE, safety_or_care_note=NOT_IN_GUIDE, citations=[]
    )
    assert result.citations == []


# AskObjectResponse.guide_answers_need_citations


def answer(answer_type: str, citations: list[Citation]) -> AskObjectResponse:
    return AskObjectResponse.model_validate(
        {
            "track_id": 1,
            "question": "Is it hot?",
            "answer": "Yes",
            "answer_type": answer_type,
            "citations": citations,
            "provider": "mock",
            "latency_ms": 1,
            "cached": False,
        }
    )


@pytest.mark.parametrize(
    ("answer_type", "citations"),
    [("guide", [CARE_CITATION]), ("visual", []), ("not_in_guide", [])],
)
def test_answer_citations_valid(answer_type: str, citations: list[Citation]) -> None:
    assert answer(answer_type, citations).answer_type == answer_type


def test_guide_answer_without_citations_is_rejected() -> None:
    with pytest.raises(ValidationError, match="at least one citation"):
        answer("guide", [])


# ModeSwitchRequest.classes_match_mode and ClassName


def test_mode_switch_valid() -> None:
    assert ModeSwitchRequest(mode=Mode.EXPLORE).classes == []
    assert ModeSwitchRequest(mode=Mode.FIND, classes=[" mug "]).classes == ["mug"]
    assert len(ModeSwitchRequest(mode=Mode.FIND, classes=["mug"] * 20).classes) == 20


@pytest.mark.parametrize(
    ("mode", "classes", "message"),
    [
        (Mode.FIND, [], "at least one class"),
        (Mode.EXPLORE, ["mug"], "does not accept classes"),
        (Mode.FIND, ["mug"] * 21, "at most 20"),
    ],
)
def test_mode_switch_invalid(mode: Mode, classes: list[str], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        ModeSwitchRequest(mode=mode, classes=classes)


@pytest.mark.parametrize("name", ["mug", "USB-C cable", "cup/glass", "a_b", "7up", "x" * 40])
def test_class_name_valid(name: str) -> None:
    assert TypeAdapter(ClassName).validate_python(name) == name


@pytest.mark.parametrize(
    "name", ["", "   ", "x" * 41, "-mug", "mug; drop", "mug\nignore", "tasse à"]
)
def test_class_name_invalid(name: str) -> None:
    with pytest.raises(ValidationError):
        TypeAdapter(ClassName).validate_python(name)


# Field limits on the remaining models


def test_extraction_valid() -> None:
    assert VlmExtraction.model_validate(EXTRACTION).object_name == "mug"


@pytest.mark.parametrize(
    "change",
    [
        {"visual_clues": []},
        {"visual_clues": ["clue"] * 6},
        {"visual_clues": ["x" * 241]},
        {"object_name": " "},
        {"material_category": "stone"},
        {"confidence": "certain"},
        {"safety_or_care_note": "Microwave-safe"},
    ],
)
def test_extraction_invalid(change: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        VlmExtraction.model_validate(EXTRACTION | change)


@pytest.mark.parametrize(
    "change",
    [
        {"frame_id": -1},
        {"frame_id": 2**32},
        {"width": 0},
        {"cache_hit_pct": 100.1},
        {"requests_left_today": -1},
        {"device": "cuda"},
    ],
)
def test_frame_limits(change: dict[str, Any]) -> None:
    FrameTelemetryEvent.model_validate(FRAME)
    with pytest.raises(ValidationError):
        FrameTelemetryEvent.model_validate(FRAME | change)


def test_ask_limits() -> None:
    assert AskObjectRequest(track_id=0, question="x" * 300).track_id == 0
    assert AskDraft(answer="x" * 600, answer_type="guide", cited_chunk_keys=["k"] * 4)
    for bad in ({"track_id": -1}, {"question": " "}, {"question": "x" * 301}):
        with pytest.raises(ValidationError):
            AskObjectRequest.model_validate({"track_id": 1, "question": "ok"} | bad)
    with pytest.raises(ValidationError):
        AskDraft(answer="ok", answer_type="guide", cited_chunk_keys=["k"] * 5)


def test_unknown_event_type_is_rejected() -> None:
    with pytest.raises(ValidationError):
        TypeAdapter[ServerEvent](ServerEvent).validate_python(FRAME | {"type": "other"})


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda e: type(e).__name__)
def test_extra_fields_are_rejected(example: ApiModel) -> None:
    with pytest.raises(ValidationError, match="Extra inputs"):
        type(example).model_validate(example.model_dump() | {"surprise": 1})
