// =============================================================================
// OrchestrateModal — task input + loading state for /api/orchestrate
// =============================================================================

import { useEffect, useRef, useState } from "react";
import type { Theme } from "../../../shared/types";
import type { OrchestrateStatus } from "../../../hooks/useOrchestrate";

type Props = {
  theme: Theme;
  initialTask?: string;
  status: OrchestrateStatus;
  error: string | null;
  onSubmit: (task: string) => void;
  onClose: () => void;
};

export default function OrchestrateModal({
  theme,
  initialTask = "",
  status,
  error,
  onSubmit,
  onClose,
}: Props) {
  const [task, setTask] = useState(initialTask);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const isLoading = status === "loading";

  // Focus textarea on open
  useEffect(() => {
    textareaRef.current?.focus();
  }, []);

  // Close on Escape (unless loading)
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !isLoading) onClose();
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [isLoading, onClose]);

  const dark = theme === "dark";
  const overlay = "fixed inset-0 z-50 flex items-center justify-center";
  const backdrop = dark ? "bg-black/60" : "bg-slate-900/40";
  const panel = dark
    ? "bg-slate-900 border border-slate-700 text-slate-100"
    : "bg-white border border-slate-200 text-slate-900";
  const textareaClass = dark
    ? "bg-slate-800 border-slate-600 text-slate-100 placeholder-slate-500 focus:ring-sky-500"
    : "bg-slate-50 border-slate-300 text-slate-900 placeholder-slate-400 focus:ring-sky-400";
  const cancelClass = dark
    ? "border border-slate-600 text-slate-300 hover:bg-slate-800"
    : "border border-slate-300 text-slate-600 hover:bg-slate-100";
  const submitClass =
    "bg-sky-600 hover:bg-sky-500 text-white disabled:opacity-50 disabled:cursor-not-allowed";

  return (
    <div className={overlay} role="dialog" aria-modal="true">
      {/* Backdrop */}
      <div
        className={`absolute inset-0 ${backdrop}`}
        onClick={() => { if (!isLoading) onClose(); }}
      />

      {/* Panel */}
      <div
        className={`relative z-10 w-full max-w-lg rounded-2xl shadow-2xl p-6 mx-4 ${panel}`}
      >
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base font-semibold">Orchestrate workflow</h2>
          {!isLoading && (
            <button
              className={`text-xs px-2 py-1 rounded ${cancelClass}`}
              onClick={onClose}
              aria-label="Close"
            >
              ✕
            </button>
          )}
        </div>

        <p className={`text-xs mb-3 ${dark ? "text-slate-400" : "text-slate-500"}`}>
          Describe what the system should do. The LLM will generate a workflow
          plan (triples) using the agent registry.
        </p>

        <textarea
          ref={textareaRef}
          className={`w-full rounded-xl border px-3 py-2 text-sm font-mono min-h-[120px] resize-y focus:outline-none focus:ring-2 ${textareaClass}`}
          value={task}
          onChange={(e) => setTask(e.target.value)}
          placeholder="Build a system that accepts user questions and sensor data, retrieves relevant knowledge from manuals…"
          disabled={isLoading}
          spellCheck={false}
        />

        {error && (
          <p className="mt-2 text-xs font-semibold text-rose-500">{error}</p>
        )}

        {isLoading && (
          <div className="mt-3 flex items-center gap-2">
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-sky-400 border-t-transparent" />
            <span className={`text-xs ${dark ? "text-slate-400" : "text-slate-500"}`}>
              Running LLM inference… this may take 20–60 s on first load.
            </span>
          </div>
        )}

        <div className="mt-4 flex justify-end gap-2">
          <button
            className={`text-xs px-4 py-2 rounded-lg font-medium ${cancelClass}`}
            onClick={onClose}
            disabled={isLoading}
          >
            Cancel
          </button>
          <button
            className={`text-xs px-4 py-2 rounded-lg font-semibold ${submitClass}`}
            onClick={() => onSubmit(task)}
            disabled={isLoading || !task.trim()}
          >
            {isLoading ? "Generating…" : "Generate plan"}
          </button>
        </div>
      </div>
    </div>
  );
}
