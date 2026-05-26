// =============================================================================
// useOrchestrate — calls POST /api/orchestrate and returns parsed triples
// =============================================================================

import { useCallback, useState } from "react";
import { orchestrate } from "../shared/api/client";
import type { AgentEntry, OrchestrateResponse, PlanTriple } from "../shared/api/types";

export type OrchestrateStatus = "idle" | "loading" | "success" | "error";

export function useOrchestrate() {
  const [status, setStatus] = useState<OrchestrateStatus>("idle");
  const [triples, setTriples] = useState<PlanTriple[]>([]);
  const [rawOutput, setRawOutput] = useState<string>("");
  const [error, setError] = useState<string | null>(null);

  const run = useCallback(
    async (task: string, agents: AgentEntry[]): Promise<OrchestrateResponse | null> => {
      if (!task.trim()) {
        setError("Task description is required.");
        return null;
      }

      setStatus("loading");
      setError(null);
      setTriples([]);
      setRawOutput("");

      try {
        const response = await orchestrate({ task, agents });
        setTriples(response.triples);
        setRawOutput(response.raw_output);
        setStatus("success");
        return response;
      } catch (err) {
        const message =
          err instanceof Error ? err.message : "Orchestration failed.";
        setError(message);
        setStatus("error");
        return null;
      }
    },
    []
  );

  const reset = useCallback(() => {
    setStatus("idle");
    setTriples([]);
    setRawOutput("");
    setError(null);
  }, []);

  return { run, reset, status, triples, rawOutput, error };
}
