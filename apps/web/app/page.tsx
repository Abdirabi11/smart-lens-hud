"use client";

import { useEffect, useState } from "react";

import { API_URL, fetchHealth } from "@/lib/api";
import type { HealthResponse } from "@/types/hud";

type State =
  | { kind: "loading" }
  | { kind: "ready"; health: HealthResponse }
  | { kind: "failed" };

export default function Page() {
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    const controller = new AbortController();
    fetchHealth(controller.signal)
      .then((health) => setState({ kind: "ready", health }))
      .catch(() => {
        if (!controller.signal.aborted) setState({ kind: "failed" });
      });
    return () => controller.abort();
  }, []);

  return (
    <main>
      <h1>Smart Lens HUD</h1>
      <h2>API health</h2>
      {state.kind === "loading" && <p role="status">Checking the vision API…</p>}
      {state.kind === "failed" && (
        <p role="alert">Could not reach the vision API at {API_URL}. Start it, then reload.</p>
      )}
      {state.kind === "ready" && (
        <dl>
          {Object.entries(state.health).map(([name, value]) => (
            <div key={name} style={{ display: "contents" }}>
              <dt>{name}</dt>
              <dd>{value === null ? "none" : String(value)}</dd>
            </div>
          ))}
        </dl>
      )}
    </main>
  );
}
