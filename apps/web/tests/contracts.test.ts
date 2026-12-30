// Two checks in one. `tsc` checks each literal against types/hud.ts, and Vitest compares it
// with JSON written by the Python models. A change on either side fails until both agree.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { expect, test } from "vitest";

import { NOT_IN_GUIDE } from "@/types/hud";
import type * as hud from "@/types/hud";

interface Contracts {
  NOT_IN_GUIDE: string;
  enums: Record<string, string[]>;
  models: Record<string, unknown>;
}

const fixture = JSON.parse(
  readFileSync(
    resolve(import.meta.dirname, "../../../services/vision-api/tests/fixtures/contracts.json"),
    "utf8",
  ),
) as Contracts;

// Record<Union, true> fails to compile when a member is missing or unknown.
interface Enums {
  Mode: Record<hud.Mode, true>;
  MaterialCategory: Record<hud.MaterialCategory, true>;
  Confidence: Record<hud.Confidence, true>;
  GuideSection: Record<hud.GuideSection, true>;
  InspectionStatus: Record<hud.InspectionStatus, true>;
  ProviderName: Record<hud.ProviderName, true>;
  ProviderState: Record<hud.ProviderState, true>;
  ErrorCode: Record<hud.ErrorCode, true>;
}

const enums: Enums = {
  Mode: {
    explore_prompt_free: true,
    find_text_prompt: true
  },
  MaterialCategory: {
    ceramic: true,
    electronics: true,
    glass: true,
    metal: true,
    plastic: true,
    textile: true,
    unknown: true,
    wood: true
  },
  Confidence: {
    high: true,
    low: true,
    medium: true
  },
  GuideSection: {
    cleaning: true,
    hazards: true,
    heat_safety: true,
    recycling: true,
    verification: true,
    visual_cues: true
  },
  InspectionStatus: {
    degraded: true,
    none: true,
    queued: true,
    ready: true,
    running: true
  },
  ProviderName: {
    detector_only: true,
    gemini: true,
    local_mlx: true,
    mock: true
  },
  ProviderState: {
    live: true,
    mock: true,
    no_consent: true,
    offline: true,
    rate_limited: true
  },
  ErrorCode: {
    bad_origin: true,
    file_too_large: true,
    invalid_model_output: true,
    mode_switch_in_progress: true,
    provider_timeout: true,
    provider_unavailable: true,
    rate_limited: true,
    track_not_found: true,
    unsupported_media: true
  }
};

interface Models {
  FrameTelemetryEvent: hud.FrameTelemetryEvent;
  InspectionEvent: hud.InspectionEvent;
  ModeEvent: hud.ModeEvent;
  AskObjectRequest: hud.AskObjectRequest;
  AskObjectResponse: hud.AskObjectResponse;
  ModeSwitchRequest: hud.ModeSwitchRequest;
  ModeSwitchResponse: hud.ModeSwitchResponse;
  DemoUploadResponse: hud.DemoUploadResponse;
  SceneSnapshot: hud.SceneSnapshot;
  GuideSearchResponse: hud.GuideSearchResponse;
  HealthResponse: hud.HealthResponse;
  ErrorResponse: hud.ErrorResponse;
}

const models: Models = {
  FrameTelemetryEvent: {
    type: "frame",
    frame_id: 4294967295,
    epoch: 3,
    captured_at: "2026-01-02T03:04:05Z",
    width: 1280,
    height: 720,
    mode: "explore_prompt_free",
    active_model: "example-model",
    device: "mps",
    fps: 24.5,
    inference_ms: 31.5,
    dropped_frames: 2,
    cache_hit_pct: 50.0,
    last_vlm_latency_ms: null,
    provider_state: "mock",
    requests_left_today: 450,
    detections: [
      {
        track_id: 12,
        class_name: "mug",
        confidence: 0.75,
        xyxy: [
          0.25,
          0.25,
          0.5,
          0.75
        ],
        mask_polygon: [
          [
            0.25,
            0.25
          ],
          [
            0.5,
            0.25
          ],
          [
            0.5,
            0.75
          ]
        ],
        is_stable: true,
        inspection_status: "ready"
      },
      {
        track_id: null,
        class_name: "pen",
        confidence: 0.5,
        xyxy: [
          0.0,
          0.0,
          0.5,
          1.0
        ],
        mask_polygon: null,
        is_stable: false,
        inspection_status: "none"
      }
    ]
  },
  InspectionEvent: {
    type: "inspection",
    epoch: 3,
    result: {
      track_id: 12,
      object_name: "mug",
      likely_material: "glazed ceramic",
      material_category: "ceramic",
      confidence: "medium",
      visual_clues: [
        "glossy glaze",
        "unglazed foot ring"
      ],
      verification_clue: "Tap it gently: ceramic rings, plastic sounds dull.",
      safety_or_care_note: "Wash with mild soap.",
      citations: [
        {
          chunk_key: "ceramic-stoneware#verification",
          title: "Ceramic and stoneware",
          section: "verification",
          quote: "Tap it gently: ceramic rings, plastic sounds dull.",
          source_url: "https://example.com/ceramic"
        },
        {
          chunk_key: "ceramic-stoneware#cleaning",
          title: "Ceramic and stoneware",
          section: "cleaning",
          quote: "Wash with mild soap.",
          source_url: null
        }
      ],
      provider: "mock",
      latency_ms: 12.5,
      cached: false,
      status: "ok",
      status_reason: null
    }
  },
  ModeEvent: {
    type: "mode",
    state: "switching",
    mode: "find_text_prompt",
    epoch: 4,
    message: null
  },
  AskObjectRequest: {
    track_id: 12,
    question: "How do I clean it?"
  },
  AskObjectResponse: {
    track_id: 12,
    question: "How do I clean it?",
    answer: "Wash with mild soap.",
    answer_type: "guide",
    citations: [
      {
        chunk_key: "ceramic-stoneware#cleaning",
        title: "Ceramic and stoneware",
        section: "cleaning",
        quote: "Wash with mild soap.",
        source_url: null
      }
    ],
    provider: "mock",
    latency_ms: 8.5,
    cached: true,
    status: "ok"
  },
  ModeSwitchRequest: {
    mode: "find_text_prompt",
    classes: [
      "mug",
      "plastic bottle"
    ]
  },
  ModeSwitchResponse: {
    mode: "find_text_prompt",
    classes: [
      "mug"
    ],
    active_model: "example-model",
    epoch: 4,
    load_ms: 850.5
  },
  DemoUploadResponse: {
    source: "image",
    epoch: 5,
    width: 960,
    height: 540,
    duration_s: null
  },
  SceneSnapshot: {
    epoch: 3,
    mode: "explore_prompt_free",
    captured_at: "2026-01-02T03:04:05Z",
    is_live: true,
    objects: [
      {
        track_id: 12,
        class_name: "mug",
        detector_confidence: 0.75,
        xyxy: [
          0.25,
          0.25,
          0.5,
          0.75
        ],
        last_seen_at: "2026-01-02T03:04:05Z",
        inspection: null
      }
    ]
  },
  GuideSearchResponse: {
    query: "clean ceramic",
    in_guide: true,
    hits: [
      {
        chunk_key: "ceramic-stoneware#cleaning",
        title: "Ceramic and stoneware",
        section: "cleaning",
        card_text: "Wash with mild soap.",
        content: "Wash with mild soap and a soft sponge.",
        source_url: null,
        rrf_score: 0.03125,
        vec_similarity: 0.75,
        vec_rank: 1,
        keyword_rank: null
      }
    ]
  },
  HealthResponse: {
    status: "ok",
    camera: "stopped",
    active_model: null,
    device: "cpu",
    provider_state: "mock",
    cloud_consent: false,
    guide_chunks: 0,
    rss_mb: 64.5,
    requests_left_today: null
  },
  ErrorResponse: {
    code: "rate_limited",
    message: "Gemini free-tier budget reached. Showing detector-only information.",
    retry_after_s: 21.5,
    fallback: {
      track_id: 12,
      object_name: "mug",
      likely_material: "unknown",
      material_category: "unknown",
      confidence: "low",
      visual_clues: [],
      verification_clue: "Not in material guide",
      safety_or_care_note: "Not in material guide",
      citations: [],
      provider: "detector_only",
      latency_ms: 4.1,
      cached: false,
      status: "degraded",
      status_reason: "rate_limited"
    }
  }
};

test("the not-in-guide text matches Python", () => {
  expect(NOT_IN_GUIDE).toBe(fixture.NOT_IN_GUIDE);
});

test("the enum values match Python", () => {
  const values = Object.fromEntries(
    Object.entries(enums).map(([name, members]) => [name, Object.keys(members).sort()]),
  );
  expect(values).toEqual(fixture.enums);
});

test("both sides cover the same models", () => {
  expect(Object.keys(models).sort()).toEqual(Object.keys(fixture.models).sort());
});

test.each(Object.entries(models))("%s matches Python JSON", (name, example) => {
  expect(example).toStrictEqual(fixture.models[name]);
});
