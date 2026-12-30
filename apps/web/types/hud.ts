export const NOT_IN_GUIDE = "Not in material guide";

export type Mode = "explore_prompt_free" | "find_text_prompt";
export type MaterialCategory =
  | "metal" | "plastic" | "glass" | "ceramic"
  | "wood" | "textile" | "electronics" | "unknown";
export type Confidence = "high" | "medium" | "low";
export type GuideSection =
  | "visual_cues" | "verification" | "heat_safety"
  | "cleaning" | "recycling" | "hazards";
export type InspectionStatus = "none" | "queued" | "running" | "ready" | "degraded";
export type ProviderName = "gemini" | "local_mlx" | "mock" | "detector_only";
export type ProviderState = "live" | "mock" | "rate_limited" | "offline" | "no_consent";
export type Box = [x1: number, y1: number, x2: number, y2: number];

export interface DetectionBox {
  track_id: number | null;
  class_name: string;
  confidence: number;
  xyxy: Box;
  mask_polygon: [number, number][] | null;
  is_stable: boolean;
  inspection_status: InspectionStatus;
}

export interface FrameTelemetryEvent {
  type: "frame";
  frame_id: number;
  epoch: number;
  captured_at: string;
  width: number;
  height: number;
  mode: Mode;
  active_model: string;
  device: "mps" | "cpu";
  fps: number;
  inference_ms: number;
  dropped_frames: number;
  cache_hit_pct: number;
  last_vlm_latency_ms: number | null;
  provider_state: ProviderState;
  requests_left_today: number | null;
  detections: DetectionBox[];
}

export interface Citation {
  chunk_key: string;
  title: string;
  section: GuideSection;
  quote: string;
  source_url: string | null;
}

export interface MaterialInspectionResult {
  track_id: number;
  object_name: string;
  likely_material: string;
  material_category: MaterialCategory;
  confidence: Confidence;
  visual_clues: string[];
  verification_clue: string;
  safety_or_care_note: string;
  citations: Citation[];
  provider: ProviderName;
  latency_ms: number;
  cached: boolean;
  status: "ok" | "degraded";
  status_reason: string | null;
}

export interface AskObjectRequest {
  track_id: number;
  question: string;
}

export interface AskObjectResponse {
  track_id: number;
  question: string;
  answer: string;
  answer_type: "visual" | "guide" | "not_in_guide";
  citations: Citation[];
  provider: ProviderName;
  latency_ms: number;
  cached: boolean;
  status: "ok" | "degraded";
}

export type ModeSwitchRequest =
  | { mode: "explore_prompt_free"; classes?: [] }
  | { mode: "find_text_prompt"; classes: string[] };

export interface ModeSwitchResponse {
  mode: Mode;
  classes: string[];
  active_model: string;
  epoch: number;
  load_ms: number;
}

export interface DemoUploadResponse {
  source: "image" | "video";
  epoch: number;
  width: number;
  height: number;
  duration_s: number | null;
}

export interface SceneObject {
  track_id: number;
  class_name: string;
  detector_confidence: number;
  xyxy: Box;
  last_seen_at: string;
  inspection: MaterialInspectionResult | null;
}

export interface SceneSnapshot {
  epoch: number;
  mode: Mode;
  captured_at: string | null;
  is_live: boolean;
  objects: SceneObject[];
}

export interface GuideHit {
  chunk_key: string;
  title: string;
  section: GuideSection;
  card_text: string;
  content: string;
  source_url: string | null;
  rrf_score: number;
  vec_similarity: number | null;
  vec_rank: number | null;
  keyword_rank: number | null;
}

export interface GuideSearchResponse {
  query: string;
  in_guide: boolean;
  hits: GuideHit[];
}

export interface HealthResponse {
  status: "ok" | "degraded";
  camera: "live" | "sample" | "stopped" | "error";
  active_model: string | null;
  device: "mps" | "cpu";
  provider_state: ProviderState;
  cloud_consent: boolean;
  guide_chunks: number;
  rss_mb: number;
  requests_left_today: number | null;
}

export type ErrorCode =
  | "bad_origin" | "track_not_found" | "mode_switch_in_progress"
  | "file_too_large" | "unsupported_media" | "rate_limited"
  | "provider_unavailable" | "provider_timeout" | "invalid_model_output";

export interface ErrorResponse {
  code: ErrorCode;
  message: string;
  retry_after_s: number | null;
  fallback: MaterialInspectionResult | null;
}

export interface InspectionEvent {
  type: "inspection";
  epoch: number;
  result: MaterialInspectionResult;
}

export interface ModeEvent {
  type: "mode";
  state: "switching" | "ready" | "failed";
  mode: Mode;
  epoch: number;
  message: string | null;
}

export type ServerEvent = FrameTelemetryEvent | InspectionEvent | ModeEvent;
