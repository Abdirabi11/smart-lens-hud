"""One example per wire model. The TypeScript tests read the same JSON.

After a deliberate contract change, rebuild the fixture from services/vision-api:

    uv run python tests/contract_examples.py
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, get_args

from vision_api import schemas as s

FIXTURE = Path(__file__).parent / "fixtures" / "contracts.json"
NOW = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)

CITATION = s.Citation(
    chunk_key="ceramic-stoneware#verification",
    title="Ceramic and stoneware",
    section=s.GuideSection.VERIFICATION,
    quote="Tap it gently: ceramic rings, plastic sounds dull.",
    source_url="https://example.com/ceramic",
)
CARE_CITATION = s.Citation(
    chunk_key="ceramic-stoneware#cleaning",
    title="Ceramic and stoneware",
    section=s.GuideSection.CLEANING,
    quote="Wash with mild soap.",
)
INSPECTION = s.MaterialInspectionResult(
    track_id=12,
    object_name="mug",
    likely_material="glazed ceramic",
    material_category=s.MaterialCategory.CERAMIC,
    confidence=s.Confidence.MEDIUM,
    visual_clues=["glossy glaze", "unglazed foot ring"],
    verification_clue=CITATION.quote,
    safety_or_care_note=CARE_CITATION.quote,
    citations=[CITATION, CARE_CITATION],
    provider="mock",
    latency_ms=12.5,
    cached=False,
)
FALLBACK = s.MaterialInspectionResult(
    track_id=12,
    object_name="mug",
    likely_material="unknown",
    material_category=s.MaterialCategory.UNKNOWN,
    confidence=s.Confidence.LOW,
    visual_clues=[],
    verification_clue=s.NOT_IN_GUIDE,
    safety_or_care_note=s.NOT_IN_GUIDE,
    citations=[],
    provider="detector_only",
    latency_ms=4.1,
    cached=False,
    status="degraded",
    status_reason="rate_limited",
)

EXAMPLES: tuple[s.ApiModel, ...] = (
    s.FrameTelemetryEvent(
        frame_id=4_294_967_295,
        epoch=3,
        captured_at=NOW,
        width=1280,
        height=720,
        mode=s.Mode.EXPLORE,
        active_model="example-model",
        device="mps",
        fps=24.5,
        inference_ms=31.5,
        dropped_frames=2,
        cache_hit_pct=50.0,
        last_vlm_latency_ms=None,
        provider_state="mock",
        requests_left_today=450,
        detections=[
            s.DetectionBox(
                track_id=12,
                class_name="mug",
                confidence=0.75,
                xyxy=(0.25, 0.25, 0.5, 0.75),
                mask_polygon=[(0.25, 0.25), (0.5, 0.25), (0.5, 0.75)],
                is_stable=True,
                inspection_status="ready",
            ),
            s.DetectionBox(
                track_id=None, class_name="pen", confidence=0.5, xyxy=(0.0, 0.0, 0.5, 1.0)
            ),
        ],
    ),
    s.InspectionEvent(epoch=3, result=INSPECTION),
    s.ModeEvent(state="switching", mode=s.Mode.FIND, epoch=4),
    s.AskObjectRequest(track_id=12, question="How do I clean it?"),
    s.AskObjectResponse(
        track_id=12,
        question="How do I clean it?",
        answer=CARE_CITATION.quote,
        answer_type="guide",
        citations=[CARE_CITATION],
        provider="mock",
        latency_ms=8.5,
        cached=True,
    ),
    s.ModeSwitchRequest(mode=s.Mode.FIND, classes=["mug", "plastic bottle"]),
    s.ModeSwitchResponse(
        mode=s.Mode.FIND, classes=["mug"], active_model="example-model", epoch=4, load_ms=850.5
    ),
    s.DemoUploadResponse(source="image", epoch=5, width=960, height=540),
    s.SceneSnapshot(
        epoch=3,
        mode=s.Mode.EXPLORE,
        captured_at=NOW,
        is_live=True,
        objects=[
            s.SceneObject(
                track_id=12,
                class_name="mug",
                detector_confidence=0.75,
                xyxy=(0.25, 0.25, 0.5, 0.75),
                last_seen_at=NOW,
            )
        ],
    ),
    s.GuideSearchResponse(
        query="clean ceramic",
        in_guide=True,
        hits=[
            s.GuideHit(
                chunk_key=CARE_CITATION.chunk_key,
                title=CARE_CITATION.title,
                section=s.GuideSection.CLEANING,
                card_text=CARE_CITATION.quote,
                content="Wash with mild soap and a soft sponge.",
                source_url=None,
                rrf_score=0.03125,
                vec_similarity=0.75,
                vec_rank=1,
                keyword_rank=None,
            )
        ],
    ),
    s.HealthResponse(
        status="ok",
        camera="stopped",
        active_model=None,
        device="cpu",
        provider_state="mock",
        cloud_consent=False,
        guide_chunks=0,
        rss_mb=64.5,
        requests_left_today=None,
    ),
    s.ErrorResponse(
        code="rate_limited",
        message="Gemini free-tier budget reached. Showing detector-only information.",
        retry_after_s=21.5,
        fallback=FALLBACK,
    ),
)

ENUMS: dict[str, list[str]] = {
    "Mode": [*s.Mode],
    "MaterialCategory": [*s.MaterialCategory],
    "Confidence": [*s.Confidence],
    "GuideSection": [*s.GuideSection],
    "InspectionStatus": [*get_args(s.InspectionStatus)],
    "ProviderName": [*get_args(s.ProviderName)],
    "ProviderState": [*get_args(s.ProviderState)],
    "ErrorCode": [*get_args(s.ErrorResponse.model_fields["code"].annotation)],
}


def build() -> dict[str, Any]:
    return {
        "NOT_IN_GUIDE": s.NOT_IN_GUIDE,
        "enums": {name: sorted(values) for name, values in ENUMS.items()},
        "models": {type(e).__name__: e.model_dump(mode="json") for e in EXAMPLES},
    }


if __name__ == "__main__":
    FIXTURE.write_text(json.dumps(build(), indent=2) + "\n")
