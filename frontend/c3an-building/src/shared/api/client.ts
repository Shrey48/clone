// =============================================================================
// API Client — typed fetch + SSE helpers
// =============================================================================

import type {
  OrchestrateRequest,
  OrchestrateResponse,
  RunEvent,
  RunRequest,
} from "./types";

// Read from Vite env; fallback to localhost for dev.
const API_BASE =
  (import.meta.env.VITE_API_URL as string | undefined) ?? "http://localhost:8000";

// ---------------------------------------------------------------------------
// Health check
// ---------------------------------------------------------------------------

export async function checkHealth(): Promise<boolean> {
  try {
    const res = await fetch(`${API_BASE}/api/health`, { method: "GET" });
    return res.ok;
  } catch {
    return false;
  }
}

// ---------------------------------------------------------------------------
// POST /api/orchestrate
// ---------------------------------------------------------------------------

export async function orchestrate(
  request: OrchestrateRequest
): Promise<OrchestrateResponse> {
  const res = await fetch(`${API_BASE}/api/orchestrate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });

  if (!res.ok) {
    const detail = await res.text().catch(() => res.statusText);
    throw new Error(`Orchestrate failed (${res.status}): ${detail}`);
  }

  return res.json() as Promise<OrchestrateResponse>;
}

// ---------------------------------------------------------------------------
// POST /api/run  →  Server-Sent Events async generator
// ---------------------------------------------------------------------------

export async function* runWorkflow(
  request: RunRequest,
  signal?: AbortSignal
): AsyncGenerator<RunEvent> {
  const res = await fetch(`${API_BASE}/api/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
    signal,
  });

  if (!res.ok) {
    const detail = await res.text().catch(() => res.statusText);
    throw new Error(`Run failed (${res.status}): ${detail}`);
  }

  const reader = res.body?.getReader();
  if (!reader) throw new Error("No response body from /api/run");

  const decoder = new TextDecoder();
  let buffer = "";

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() ?? "";

      for (const line of lines) {
        if (!line.startsWith("data: ")) continue;
        try {
          const event = JSON.parse(line.slice(6)) as RunEvent;
          yield event;
          if (event.type === "pipeline_complete" || event.type === "error") return;
        } catch {
          // skip malformed SSE line
        }
      }
    }
  } finally {
    reader.releaseLock();
  }
}
