import "@fontsource/dm-sans/400.css";
import "@fontsource/dm-sans/500.css";
import "@fontsource/dm-sans/600.css";
import "@fontsource/dm-sans/700.css";
import { lazy, Suspense } from "react";
import { createRoot } from "react-dom/client";
import { AgentWorkspace } from "./agent-workspace";
import { FixtureWorkspace } from "./fixture-workspace";
import { TraceWorkspace } from "./trace-workspace";
import { LiveWorkspace } from "./live-workspace";
import "./style.css";
import "./theme";

const EvaluationWorkspace = lazy(() =>
  import("./evaluation-workspace").then((module) => ({
    default: module.EvaluationWorkspace,
  })),
);

createRoot(document.getElementById("root")!).render(
  new URLSearchParams(location.search).get("workspace") === "evaluation" ? (
    <Suspense
      fallback={
        <div className="eval-loading" role="status">
          Opening evaluation artifact…
        </div>
      }
    >
      <EvaluationWorkspace />
    </Suspense>
  ) : new URLSearchParams(location.search).get("mode") === "fixture" ? (
    <FixtureWorkspace />
  ) : new URLSearchParams(location.search).get("workspace") === "traces" ? (
    <TraceWorkspace />
  ) : new URLSearchParams(location.search).get("workspace") === "agent" ? (
    <AgentWorkspace />
  ) : (
    <LiveWorkspace />
  ),
);
