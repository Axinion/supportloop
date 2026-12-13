import { Code2, X } from "lucide-react";
import { useState, type RefObject } from "react";
import { TraceExplorer } from "./trace-explorer";
import type { Trace } from "../api";
import type { useChat } from "../use-chat";
import { Button } from "./ui/button";
export function Diagnostics({
  trace,
  chat,
  latency,
  panelRef,
  onClose,
  sessionId,
  recordingsEnabled,
  onSource,
}: {
  trace: Trace | null;
  chat: Pick<
    ReturnType<typeof useChat>,
    "firstDisplayMs" | "firstDisplayRunId"
  >;
  latency: number | null;
  panelRef: RefObject<HTMLElement | null>;
  onClose: () => void;
  sessionId?: string;
  recordingsEnabled?: boolean;
  onSource?: (id: string, version: number) => void;
}) {
  const [tab, setTab] = useState("overview");
  return (
    <section
      ref={panelRef}
      tabIndex={-1}
      className={
        tab === "recordings" ? "diagnostics trace-inspector" : "diagnostics"
      }
      id="session-diagnostics"
      aria-label="Session diagnostics"
    >
      <div className="diagnostics-header">
        <h2>
          <Code2 size={18} />
          Session diagnostics
        </h2>
        <Button
          variant="ghost"
          size="icon"
          aria-label="Close diagnostics"
          onClick={() => {
            onClose();
          }}
        >
          <X size={18} />
        </Button>
      </div>
      {recordingsEnabled && sessionId && (
        <div
          className="inspector-tabs"
          role="group"
          aria-label="Inspector view"
        >
          <button
            aria-pressed={tab === "overview"}
            onClick={() => setTab("overview")}
          >
            Runtime overview
          </button>
          <button
            aria-pressed={tab === "recordings"}
            onClick={() => setTab("recordings")}
          >
            Recorded runs
          </button>
        </div>
      )}
      {tab === "recordings" && sessionId && onSource ? (
        <TraceExplorer
          key={sessionId}
          sessionId={sessionId}
          onSource={onSource}
        />
      ) : (
        <>
          <div className="metric-grid">
            <div>
              <span>Session version</span>
              <strong>{trace?.session_version ?? "—"}</strong>
            </div>
            <div>
              <span>Provider first token</span>
              <strong>
                {trace?.last_run?.provider_ttft_ms == null
                  ? "Unavailable"
                  : `${trace.last_run.provider_ttft_ms} ms`}
              </strong>
              <small>{trace?.model ?? "No provider request"}</small>
            </div>
            <div>
              <span>Model usage</span>
              <strong>
                {trace?.input_tokens == null
                  ? "Unavailable"
                  : `${trace.input_tokens} in / ${trace.output_tokens ?? "—"} out`}
              </strong>
              <small>
                {trace?.last_run?.usage_source ?? "Provider usage unavailable"}
              </small>
            </div>
            <div>
              <span>Paid-rate estimate</span>
              <strong>
                {trace?.estimated_cost_usd == null
                  ? "Unavailable"
                  : `$${trace.estimated_cost_usd.toFixed(6)}`}
              </strong>
              <small>Free-tier demo · comparison estimate</small>
            </div>
          </div>
          <div className="metric-grid secondary-metrics">
            <div>
              <span>First streamed display</span>
              <strong>
                {chat.firstDisplayMs === null ||
                chat.firstDisplayRunId !== trace?.last_run?.id
                  ? "Unavailable"
                  : `${chat.firstDisplayMs} ms`}
              </strong>
              <small>This browser connection</small>
            </div>
            <div>
              <span>Total run time</span>
              <strong>
                {trace?.last_run?.total_ms == null
                  ? "Unavailable"
                  : `${trace.last_run.total_ms} ms`}
              </strong>
            </div>
            <div>
              <span>Last session change</span>
              <strong>
                {latency === null ? "Unavailable" : `${latency} ms`}
              </strong>
              <small>Browser round trip</small>
            </div>
            <div>
              <span>Run status</span>
              <strong>{trace?.last_run?.status ?? "No run yet"}</strong>
              <small>{trace?.last_run?.finish_reason ?? ""}</small>
            </div>
          </div>
          <div className="metric-grid secondary-metrics">
            <div>
              <span>First saved answer</span>
              <strong>
                {trace?.last_run?.release_ms == null
                  ? "Unavailable"
                  : `${trace.last_run.release_ms} ms`}
              </strong>
              <small>Server persistence transaction; not screen paint</small>
            </div>
            <div>
              <span>Shared daily reservations</span>
              <strong>
                {trace?.dispatch_budget?.reserved != null &&
                trace?.dispatch_budget?.limit != null
                  ? `${trace.dispatch_budget.reserved} / ${trace.dispatch_budget.limit}`
                  : "Unavailable"}
              </strong>
              <small>Text + embedding attempts · resets midnight Pacific</small>
            </div>
            <div>
              <span>Lease reconciliation</span>
              <strong>{trace?.reconciliation ?? "Unavailable"}</strong>
              <small>Background check every 30 seconds</small>
            </div>
            <div>
              <span>Transcript cleanup</span>
              <strong>
                {trace
                  ? trace.retention_enabled
                    ? "Enabled"
                    : "Not enabled"
                  : "Unavailable"}
              </strong>
              <small>
                {trace?.retention_enabled
                  ? "Expired sessions removed; maximum seven days"
                  : trace
                    ? "Cleanup not enabled; expired sessions inaccessible"
                    : "Cleanup status awaits storage response"}
              </small>
            </div>
          </div>
          <p>
            Browser audio measurements describe scheduled playback and local
            queue clearing. Acoustic onset and speech-detection delay are
            unavailable. Browser values are client reported.
          </p>
          <p>
            Paid-rate comparison uses total output including thinking when
            provider usage is available. Rates checked{" "}
            {trace?.rate_date ?? "2026-11-30"}.
          </p>
          {trace?.last_run?.response_kind === "grounded" && (
            <p>
              Policy delivery uses validated source excerpts. No text model was
              called for this answer. Embedding usage is separate.
            </p>
          )}
          {trace && (
            <details className="prompt-trace">
              <summary>Shared dispatch accounting</summary>
              <pre>{JSON.stringify(trace.dispatch_budget, null, 2)}</pre>
              <p>
                Embedding items are separate from HTTP calls. Historical batch
                sizes and provider quota-unit accounting are unavailable.
                Application limits do not establish a billing ceiling; provider
                Free settings do.
              </p>
            </details>
          )}
          {trace?.last_run?.grounding && (
            <details className="prompt-trace">
              <summary>Evidence and release decision</summary>
              <pre>{JSON.stringify(trace.last_run.grounding, null, 2)}</pre>
              <p>
                Source versions and exact approved passages are recorded here.
                Retrieval scores are ranking signals, not confidence
                probabilities.
              </p>
            </details>
          )}
          {!!trace?.tool_events?.length && (
            <details className="prompt-trace">
              <summary>Recorded tool steps</summary>
              <pre>{JSON.stringify(trace.tool_events, null, 2)}</pre>
            </details>
          )}
          {!!Object.keys(trace?.last_run?.voice_metrics ?? {}).length && (
            <details className="prompt-trace">
              <summary>Voice measurements</summary>
              <pre>
                {JSON.stringify(trace?.last_run?.voice_metrics, null, 2)}
              </pre>
            </details>
          )}
          {trace?.prompt_version && (
            <details className="prompt-trace">
              <summary>Sanitized prompt · {trace.prompt_version}</summary>
              <pre>
                {JSON.stringify(
                  { system: trace.system_prompt, messages: trace.prompt },
                  null,
                  2,
                )}
              </pre>
            </details>
          )}
        </>
      )}
    </section>
  );
}
