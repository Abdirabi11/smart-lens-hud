import type { HealthResponse } from "@/types/hud";

export const API_URL = "http://127.0.0.1:8000";

export async function fetchHealth(signal?: AbortSignal): Promise<HealthResponse> {
  const response = await fetch(`${API_URL}/health`, { cache: "no-store", signal });
  if (!response.ok) throw new Error(`Health check returned HTTP ${response.status}`);
  return (await response.json()) as HealthResponse;
}
