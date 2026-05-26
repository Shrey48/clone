// =============================================================================
// API Types — mirrors the Pydantic models in API/models.py
// =============================================================================

export type AgentStream = {
  mandatory: string[];
  optional?: string[];
};

export type AgentEntry = {
  id: string;
  name: string;
  description: string;
  capabilities: string[];
  input_data_streams: AgentStream;
  output_data_streams: AgentStream;
};

// ---------------------------------------------------------------------------
// POST /api/orchestrate
// ---------------------------------------------------------------------------

export type OrchestrateRequest = {
  task: string;
  agents: AgentEntry[];
};

export type PlanTriple = {
  from: string;
  op: "seq" | "brn" | "agg";
  to: string;
};

export type OrchestrateResponse = {
  triples: PlanTriple[];
  raw_output: string;
};

// ---------------------------------------------------------------------------
// POST /api/run  (Server-Sent Events)
// ---------------------------------------------------------------------------

export type BlockSpec = {
  id: string;
  name: string;
  agentId?: string;
};

export type RunRequest = {
  triples: PlanTriple[];
  blocks?: BlockSpec[];
};

export type RunEvent =
  | {
      type: "pipeline_start";
      total_steps: number;
      agents: string[];
    }
  | {
      type: "step_start";
      step: number;
      agent: string;
      agent_id: string;
      op: string;
    }
  | {
      type: "step_complete";
      step: number;
      agent: string;
      output: Record<string, unknown>;
    }
  | {
      type: "step_error";
      step: number;
      agent: string;
      error: string;
    }
  | {
      type: "pipeline_complete";
      summary: {
        total: number;
        completed: number;
        errored: number;
        duration_note: string;
      };
    }
  | {
      type: "error";
      message: string;
    };
