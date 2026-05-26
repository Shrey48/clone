import React, { type ReactElement } from "react";

type Props = {
  theme: "light" | "dark";
};

export default function AgentViewLoadingScreen({ theme }: Props): ReactElement {
  const surfaceClass =
    theme === "dark" ? "bg-slate-950 text-slate-100" : "bg-slate-50 text-slate-900";
  const spinnerClass =
    theme === "dark"
      ? "border-slate-800 border-t-slate-100"
      : "border-slate-200 border-t-slate-700";

  return React.createElement(
    "div",
    { className: `absolute inset-0 z-50 flex items-center justify-center ${surfaceClass}` },
    React.createElement(
      "div",
      { className: "flex flex-col items-center gap-4" },
      React.createElement("div", { className: `h-10 w-10 animate-spin rounded-full border-4 ${spinnerClass}` }),
      React.createElement("div", { className: "text-sm font-semibold tracking-wide" }, "Loading agent view…")
    )
  );
}
