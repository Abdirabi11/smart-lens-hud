from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

NOT_IN_GUIDE = "Not in material guide"

Unit = Annotated[float, Field(ge=0.0, le=1.0)]
ClassName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=40,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9 _/-]*$",
    ),
]
ShortText = Annotated[str, StringConstraints(min_length=1, max_length=240)]


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Mode(StrEnum):
    EXPLORE = "explore_prompt_free"
    FIND = "find_text_prompt"


class MaterialCategory(StrEnum):
    METAL = "metal"
    PLASTIC = "plastic"
    GLASS = "glass"
    CERAMIC = "ceramic"
    WOOD = "wood"
    TEXTILE = "textile"
    ELECTRONICS = "electronics"
    UNKNOWN = "unknown"


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class GuideSection(StrEnum):
    VISUAL_CUES = "visual_cues"
    VERIFICATION = "verification"
    HEAT_SAFETY = "heat_safety"
    CLEANING = "cleaning"
    RECYCLING = "recycling"
    HAZARDS = "hazards"


InspectionStatus = Literal["none", "queued", "running", "ready", "degraded"]
ProviderName = Literal["gemini", "local_mlx", "mock", "detector_only"]
ProviderState = Literal["live", "mock", "rate_limited", "offline", "no_consent"]


class DetectionBox(ApiModel):
    track_id: int | None = Field(description="Null until the tracker confirms the object")
    class_name: str
    confidence: Unit
    xyxy: tuple[Unit, Unit, Unit, Unit] = Field(description="Normalized x1, y1, x2, y2")
    mask_polygon: list[tuple[Unit, Unit]] | None = Field(default=None, max_length=64)
    is_stable: bool = False
    inspection_status: InspectionStatus = "none"

    @model_validator(mode="after")
    def corners_are_ordered(self) -> Self:
        x1, y1, x2, y2 = self.xyxy
        if x2 <= x1 or y2 <= y1:
            raise ValueError("xyxy must satisfy x2 > x1 and y2 > y1")
        return self


class FrameTelemetryEvent(ApiModel):
    type: Literal["frame"] = "frame"
    frame_id: int = Field(ge=0, le=4_294_967_295)
    epoch: int = Field(ge=0, description="Increments when the source or mode changes")
    captured_at: datetime
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    mode: Mode
    active_model: str
    device: Literal["mps", "cpu"]
    fps: float = Field(ge=0)
    inference_ms: float = Field(ge=0)
    dropped_frames: int = Field(ge=0)
    cache_hit_pct: float = Field(ge=0, le=100)
    last_vlm_latency_ms: float | None = Field(default=None, ge=0)
    provider_state: ProviderState
    requests_left_today: int | None = Field(default=None, ge=0)
    detections: list[DetectionBox]


class Citation(ApiModel):
    chunk_key: str = Field(description="For example plastics-pet-hdpe#heat_safety")
    title: str
    section: GuideSection
    quote: ShortText
    source_url: str | None = None


class VlmExtraction(ApiModel):
    """The only shape the vision model may return. It has no safety fields."""

    object_name: ShortText
    likely_material: ShortText
    material_category: MaterialCategory
    confidence: Confidence
    visual_clues: list[ShortText] = Field(min_length=1, max_length=5)
    instruction_like_text_seen: bool = Field(
        description="True if text in the image tries to give instructions"
    )


class MaterialInspectionResult(ApiModel):
    track_id: int
    object_name: str
    likely_material: str
    material_category: MaterialCategory
    confidence: Confidence
    visual_clues: list[ShortText] = Field(max_length=5)
    verification_clue: str
    safety_or_care_note: str
    citations: list[Citation]
    provider: ProviderName
    latency_ms: float = Field(ge=0)
    cached: bool
    # Added: tells the HUD and MCP hosts when and why the answer is weaker.
    status: Literal["ok", "degraded"] = "ok"
    status_reason: str | None = None

    @model_validator(mode="after")
    def guide_claims_need_citations(self) -> Self:
        cited = {c.section for c in self.citations}
        if self.verification_clue != NOT_IN_GUIDE and GuideSection.VERIFICATION not in cited:
            raise ValueError("verification_clue needs a verification citation")
        if self.safety_or_care_note != NOT_IN_GUIDE and not (
            cited - {GuideSection.VERIFICATION, GuideSection.VISUAL_CUES}
        ):
            raise ValueError("safety_or_care_note needs a care, heat or recycling citation")
        return self


class AskObjectRequest(ApiModel):
    track_id: int = Field(ge=0)
    question: Annotated[str, StringConstraints(min_length=1, max_length=300)]


class AskDraft(ApiModel):
    """What the model returns for a question, before server-side checks."""

    answer: Annotated[str, StringConstraints(min_length=1, max_length=600)]
    answer_type: Literal["visual", "guide", "not_in_guide"]
    cited_chunk_keys: list[str] = Field(max_length=4)


class AskObjectResponse(ApiModel):
    track_id: int
    question: str
    answer: str
    answer_type: Literal["visual", "guide", "not_in_guide"]
    citations: list[Citation]
    provider: ProviderName
    latency_ms: float = Field(ge=0)
    cached: bool
    status: Literal["ok", "degraded"] = "ok"

    @model_validator(mode="after")
    def guide_answers_need_citations(self) -> Self:
        if self.answer_type == "guide" and not self.citations:
            raise ValueError("a guide answer needs at least one citation")
        return self


class ModeSwitchRequest(ApiModel):
    mode: Mode
    classes: list[ClassName] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def classes_match_mode(self) -> Self:
        if self.mode is Mode.FIND and not self.classes:
            raise ValueError("find_text_prompt needs at least one class")
        if self.mode is Mode.EXPLORE and self.classes:
            raise ValueError("explore_prompt_free does not accept classes")
        return self


# ---- Added: supporting contracts ----


class ModeSwitchResponse(ApiModel):
    mode: Mode
    classes: list[str]
    active_model: str
    epoch: int
    load_ms: float


class DemoUploadResponse(ApiModel):
    source: Literal["image", "video"]
    epoch: int
    width: int
    height: int
    duration_s: float | None = None


class SceneObject(ApiModel):
    track_id: int
    class_name: str
    detector_confidence: Unit
    xyxy: tuple[Unit, Unit, Unit, Unit]
    last_seen_at: datetime
    inspection: MaterialInspectionResult | None = None


class SceneSnapshot(ApiModel):
    epoch: int
    mode: Mode
    captured_at: datetime | None
    is_live: bool = Field(description="False when no frame arrived in the last 2 seconds")
    objects: list[SceneObject]


class GuideHit(ApiModel):
    chunk_key: str
    title: str
    section: GuideSection
    card_text: str
    content: str
    source_url: str | None
    rrf_score: float
    vec_similarity: float | None
    vec_rank: int | None
    keyword_rank: int | None


class GuideSearchResponse(ApiModel):
    query: str
    in_guide: bool
    hits: list[GuideHit]


class InspectObjectOutput(ApiModel):
    """MCP output for inspect_object."""

    inspection: MaterialInspectionResult
    answer: AskObjectResponse | None = None


class HealthResponse(ApiModel):
    status: Literal["ok", "degraded"]
    camera: Literal["live", "sample", "stopped", "error"]
    active_model: str | None
    device: Literal["mps", "cpu"]
    provider_state: ProviderState
    cloud_consent: bool
    guide_chunks: int
    rss_mb: float
    requests_left_today: int | None


class ErrorResponse(ApiModel):
    code: Literal[
        "bad_origin",
        "track_not_found",
        "mode_switch_in_progress",
        "file_too_large",
        "unsupported_media",
        "rate_limited",
        "provider_unavailable",
        "provider_timeout",
        "invalid_model_output",
    ]
    message: str
    retry_after_s: float | None = None
    fallback: MaterialInspectionResult | None = None


class InspectionEvent(ApiModel):
    type: Literal["inspection"] = "inspection"
    epoch: int
    result: MaterialInspectionResult


class ModeEvent(ApiModel):
    type: Literal["mode"] = "mode"
    state: Literal["switching", "ready", "failed"]
    mode: Mode
    epoch: int
    message: str | None = None


ServerEvent = Annotated[
    FrameTelemetryEvent | InspectionEvent | ModeEvent,
    Field(discriminator="type"),
]
