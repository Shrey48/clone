// =============================================================================
// useRunPipeline — streams POST /api/run SSE events
// =============================================================================

import { useCallback, useRef, useState } from "react";
import { runWorkflow } from "../shared/api/client";
import type { BlockSpec, PlanTriple, RunEvent } from "../shared/api/types";

export type RunLogEntry = { event: RunEvent; ts: number };
export type RunStatus = "idle" | "running" | "complete" | "error";

export function useRunPipeline() {
  const [status, setStatus] = useState<RunStatus>("idle");
  const [log, setLog] = useState<RunLogEntry[]>([]);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const start = useCallback(
    async (triples: PlanTriple[], blocks?: BlockSpec[]) => {
      // Cancel any in-flight run first
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      setStatus("running");
      setLog([]);
      setError(null);

      try {
        for await (const event of runWorkflow(
          { triples, blocks },
          controller.signal
        )) {
          setLog((prev) => [...prev, { event, ts: Date.now() }]);

          if (event.type === "pipeline_complete") {
            setStatus("complete");
            return;
          }
          if (event.type === "error") {
            setError(event.message);
            setStatus("error");
            return;
          }
        }
        // Stream ended without explicit complete event
        setStatus("complete");
      } catch (err) {
        if ((err as { name?: string }).name === "AbortError") {
          setStatus("idle");
          return;
        }
        const message = err instanceof Error ? err.message : "Run failed.";
        setError(message);
        setStatus("error");
      }
    },
    []
  );

  const stop = useCallback(() => {
    abortRef.current?.abort();
    setStatus("idle");
  }, []);

  const reset = useCallback(() => {
    abortRef.current?.abort();
    setStatus("idle");
    setLog([]);
    setError(null);
  }, []);

  return { start, stop, reset, status, log, error };
}
