// =============================================================================
// RunPanel — sliding drawer showing live SSE execution events
// =============================================================================

import { useEffect, useRef } from "react";
import type { Theme } from "../../../shared/types";
import type { RunLogEntry, RunStatus } from "../../../hooks/useRunPipeline";
import type { RunEvent } from "../../../shared/api/types";

type Props = {
  theme: Theme;
  status: RunStatus;
  log: RunLogEntry[];
  error: string | null;
  onStop: () => void;
  onClose: () => void;
};

// ---------------------------------------------------------------------------
// Event row
// ---------------------------------------------------------------------------

function eventLabel(event: RunEvent): { icon: string; text: string; cls: string } {
  switch (event.type) {
    case "pipeline_start":
      return {
        icon: "▶",
        text: `Pipeline started — ${event.total_steps} step${event.total_steps === 1 ? "" : "s"}`,
        cls: "text-sky-400",
      };
    case "step_start":
      return {
        icon: "⟳",
        text: `[${event.step}] ${event.agent} — ${event.op}`,
        cls: "text-slate-400",
      };
    case "step_complete":
      return {
        icon: "✓",
        text: `[${event.step}] ${event.agent} done`,
        cls: "text-emerald-400",
      };
    case "step_error":
      return {
        icon: "✕",
        text: `[${event.step}] ${event.agent} error: ${event.error}`,
        cls: "text-rose-400",
      };
    case "pipeline_complete":
      return {
        icon: "■",
        text: `Complete — ${event.summary.completed}/${event.summary.total} succeeded`,
        cls: "text-sky-300",
      };
    case "error":
      return { icon: "✕", text: `Error: ${event.message}`, cls: "text-rose-400" };
    default:
      return { icon: "·", text: JSON.stringify(event), cls: "text-slate-500" };
  }
}

function EventRow({ entry }: { entry: RunLogEntry }) {
  const { icon, text, cls } = eventLabel(entry.event);
  const ts = new Date(entry.ts).toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
  return (
    <div className="flex items-start gap-2 py-1 text-xs font-mono">
      <span className={`shrink-0 w-4 text-center ${cls}`}>{icon}</span>
      <span className="shrink-0 text-slate-600">{ts}</span>
      <span className={cls}>{text}</span>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Panel
// ---------------------------------------------------------------------------

export default function RunPanel({ theme, status, log, error, onStop, onClose }: Props) {
  const dark = theme === "dark";
  const scrollRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom as new events arrive
  useEffect(() => {
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [log]);

  const panelBg = dark ? "bg-slate-900 border-slate-700" : "bg-white border-slate-200";
  const titleCls = dark ? "text-slate-100" : "text-slate-900";
  const logBg = dark ? "bg-slate-950" : "bg-slate-50";
  const emptyText = dark ? "text-slate-600" : "text-slate-400";

  const statusBadge =
    status === "running"
      ? "bg-sky-500/20 text-sky-400"
      : status === "complete"
        ? "bg-emerald-500/20 text-emerald-400"
        : status === "error"
          ? "bg-rose-500/20 text-rose-400"
          : "bg-slate-500/20 text-slate-400";

  const statusLabel =
    status === "running"
      ? "Running…"
      : status === "complete"
        ? "Complete"
        : status === "error"
          ? "Error"
          : "Idle";

  return (
    // Fixed panel anchored to the right side of the viewport
    <div
      className={`fixed right-0 top-0 bottom-0 z-40 flex w-80 flex-col border-l shadow-2xl ${panelBg}`}
    >
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-inherit">
        <div className="flex items-center gap-2">
          <span className={`text-sm font-semibold ${titleCls}`}>Run</span>
          <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${statusBadge}`}>
            {statusLabel}
          </span>
        </div>
        <div className="flex items-center gap-2">
          {status === "running" && (
            <button
              className="text-xs font-semibold text-rose-400 hover:text-rose-300"
              onClick={onStop}
            >
              Stop
            </button>
          )}
          <button
            className={`text-xs ${dark ? "text-slate-500 hover:text-slate-300" : "text-slate-400 hover:text-slate-700"}`}
            onClick={onClose}
            aria-label="Close run panel"
          >
            ✕
          </button>
        </div>
      </div>

      {/* Running spinner */}
      {status === "running" && (
        <div className={`flex items-center gap-2 px-4 py-2 text-xs ${dark ? "text-slate-400" : "text-slate-500"}`}>
          <span className="h-3 w-3 animate-spin rounded-full border-2 border-sky-400 border-t-transparent" />
          Executing pipeline…
        </div>
      )}

      {/* API error */}
      {error && status === "error" && (
        <div className="mx-3 mt-2 rounded-lg bg-rose-500/10 px-3 py-2 text-xs font-semibold text-rose-400">
          {error}
        </div>
      )}

      {/* Event log */}
      <div
        ref={scrollRef}
        className={`min-h-0 flex-1 overflow-y-auto px-3 py-2 ${logBg}`}
      >
        {log.length === 0 ? (
          <p className={`text-xs text-center mt-8 ${emptyText}`}>
            Events will appear here…
          </p>
        ) : (
          log.map((entry, i) => <EventRow key={i} entry={entry} />)
        )}
      </div>

      {/* Summary footer */}
      {status === "complete" && log.length > 0 && (() => {
        const last = log[log.length - 1].event;
        if (last.type !== "pipeline_complete") return null;
        const { total, completed, errored } = last.summary;
        return (
          <div className={`px-4 py-3 border-t border-inherit text-xs ${dark ? "text-slate-400" : "text-slate-600"}`}>
            <span className="text-emerald-400 font-semibold">{completed}</span>/{total} agents completed
            {errored > 0 && (
              <> · <span className="text-rose-400 font-semibold">{errored}</span> errored</>
            )}
          </div>
        );
      })()}
    </div>
  );
}
