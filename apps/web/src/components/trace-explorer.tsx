import { useEffect, useRef, useState } from "react";
import {
  ArrowLeft,
  Copy,
  Download,
  FileText,
  Pause,
  Play,
  RefreshCw,
  Search,
  ShieldCheck,
} from "lucide-react";
import type { components } from "../../../../packages/shared/api";
import { api, ApiError } from "../api";
import { Modal } from "./modal";
import { Button } from "./ui/button";

type Page = components["schemas"]["TracePage"];
type Recording = components["schemas"]["TraceRecording"];
const ms = (value: number | null | undefined) =>
  value == null ? "Unavailable" : `${Math.round(value)} ms`;
const title = (value: string) => value.toLowerCase().replaceAll("_", " ");

export function TraceExplorer({
  sessionId,
  onSource,
}: {
  sessionId: string;
  onSource: (id: string, version: number) => void;
}) {
  const [page, setPage] = useState<Page | null>(null);
  const [recording, setRecording] = useState<Recording | null>(null);
  const [status, setStatus] = useState("");
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [cursor, setCursor] = useState<string | null>(null);
  const [past, setPast] = useState<(string | null)[]>([]);
  const [eventPast, setEventPast] = useState<number[]>([]);
  const [after, setAfter] = useState(0);
  const [position, setPosition] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [sandbox, setSandbox] = useState(false);
  const request = useRef(0);
  const base = `/api/sessions/${sessionId}/trace-runs`;
  const summary = recording?.summary;
  const selected = recording?.events[position];

  async function loadPage() {
    const current = ++request.current;
    setBusy(true);
    setError("");
    try {
      const value = await api<Page>(
        `${base}?limit=20${cursor ? `&cursor=${cursor}` : ""}${status ? `&status=${status}` : ""}${search ? `&q=${encodeURIComponent(search)}` : ""}`,
      );
      if (current === request.current) setPage(value);
    } catch (e) {
      if (current === request.current)
        setError(e instanceof Error ? e.message : "Trace list unavailable.");
    } finally {
      if (current === request.current) setBusy(false);
    }
  }
  useEffect(() => {
    setRecording(null);
    setPlaying(false);
    void loadPage();
    return () => {
      request.current++;
    };
  }, [sessionId, status, search, cursor]);
  useEffect(() => {
    if (!playing || !recording?.events.length) return;
    const stop = () => {
      if (document.hidden) setPlaying(false);
    };
    document.addEventListener("visibilitychange", stop);
    const timer = setInterval(
      () =>
        setPosition((index) =>
          Math.min(index + 1, recording.events.length - 1),
        ),
      450,
    );
    return () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", stop);
    };
  }, [playing, recording]);
  useEffect(() => {
    if (playing && recording && position >= recording.events.length - 1)
      setPlaying(false);
  }, [position, playing, recording]);
  async function open(id: string, sequence = 0, reset = true) {
    const current = ++request.current;
    setBusy(true);
    setError("");
    setPlaying(false);
    try {
      const value = await api<Recording>(
        `${base}/${id}?after=${sequence}&limit=100`,
      );
      if (current === request.current) {
        setRecording(value);
        setPosition(0);
        setAfter(sequence);
        if (reset) setEventPast([]);
      }
    } catch (e) {
      if (current === request.current)
        setError(e instanceof Error ? e.message : "Recording unavailable.");
    } finally {
      if (current === request.current) setBusy(false);
    }
  }
  async function copy() {
    if (!summary) return;
    try {
      await navigator.clipboard.writeText(summary.trace_id);
      setNotice("Trace reference copied.");
    } catch {
      setNotice("Copy unavailable. Select the trace reference shown below.");
    }
  }
  async function download(format: "json" | "csv") {
    if (!summary || busy) return;
    setBusy(true);
    setError("");
    try {
      const response = await fetch(
        `${base}/${summary.trace_id}/export?format=${format}`,
        {
          credentials: "same-origin",
          headers: { "X-SupportLoop-Client": "web" },
          signal: AbortSignal.timeout(20000),
        },
      );
      if (!response.ok)
        throw new ApiError(
          response.status,
          "Export unavailable. Reload the authorized recording before trying again.",
        );
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `supportloop-trace-${summary.trace_id}.${format}`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setNotice(`Sanitized ${format.toUpperCase()} summary exported.`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Export failed.");
    } finally {
      setBusy(false);
    }
  }
  function resetFilters() {
    setCursor(null);
    setPast([]);
  }
  return (
    <div className="trace-explorer">
      <div className="trace-intro">
        <span className="context-pill">
          <ShieldCheck size={12} /> Read-only recordings
        </span>
        <p>
          Inspect recorded execution. Playback never calls a model or repeats an
          account action. Only your current session generation is visible.
        </p>
      </div>
      <p role="status" className="sr-only">
        {notice}
      </p>
      {error && (
        <div className="error-banner" role="alert">
          <p>{error}</p>
          <Button
            variant="outline"
            size="small"
            disabled={busy}
            onClick={() => void loadPage()}
          >
            Reload trace list
          </Button>
        </div>
      )}
      {!recording ? (
        <>
          <form
            className="trace-filters"
            onSubmit={(e) => {
              e.preventDefault();
              resetFilters();
              setSearch(query.trim());
            }}
          >
            <label>
              <Search size={15} />
              <input
                aria-label="Search recorded runs"
                maxLength={64}
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Trace ID, type or error class"
              />
            </label>
            <select
              aria-label="Filter run status"
              value={status}
              onChange={(e) => {
                resetFilters();
                setStatus(e.target.value);
              }}
            >
              <option value="">All statuses</option>
              <option value="completed">Completed</option>
              <option value="failed">Failed</option>
              <option value="cancelled">Cancelled</option>
              <option value="running">Running</option>
              <option value="pending">Pending</option>
            </select>
            <Button
              type="submit"
              size="small"
              variant="outline"
              disabled={busy}
            >
              Search
            </Button>
            <Button
              type="button"
              size="icon"
              variant="ghost"
              aria-label="Refresh recorded runs"
              disabled={busy}
              onClick={() => void loadPage()}
            >
              <RefreshCw size={16} />
            </Button>
          </form>
          {page && (
            <>
              <div className="metric-grid trace-metrics">
                <div>
                  <span>Matching runs</span>
                  <strong>{page.stats.sample_size}</strong>
                  <small>Current session · selected filters</small>
                </div>
                <div>
                  <span>Completed latency p50 / p95</span>
                  <strong>
                    {ms(page.stats.p50_ms)} / {ms(page.stats.p95_ms)}
                  </strong>
                  <small>
                    {page.stats.measured_count} monotonic samples · excludes
                    unavailable timings
                  </small>
                </div>
              </div>
              <div
                className="trace-distribution"
                aria-label="Run status distribution"
              >
                {(
                  [
                    ["Completed", page.stats.completed],
                    ["Failed", page.stats.failed],
                    ["Cancelled", page.stats.cancelled],
                    ["Active", page.stats.active],
                  ] as const
                ).map(([name, count]) => (
                  <div key={name}>
                    <span>{name}</span>
                    <meter
                      min={0}
                      max={Math.max(1, page.stats.sample_size)}
                      value={count}
                    >
                      {count}
                    </meter>
                    <strong>{count}</strong>
                  </div>
                ))}
              </div>
            </>
          )}
          {busy && (
            <p role="status" className="trace-empty">
              Loading recorded runs…
            </p>
          )}
          {!busy && page?.items.length === 0 && (
            <div className="trace-empty">
              <FileText size={26} />
              <h3>No matching runs</h3>
              <p>
                Record a support answer in the customer workspace, or change the
                filter. No operational data from other visitors is shown.
              </p>
            </div>
          )}
          <div className="trace-run-list">
            {page?.items.map((item) => (
              <button
                key={item.trace_id}
                className="trace-run"
                disabled={busy}
                onClick={() => void open(item.trace_id)}
              >
                <div>
                  <span className="trace-status" data-status={item.status}>
                    {item.status}
                  </span>
                  <strong>{title(item.decision ?? item.response_kind)}</strong>
                  <time dateTime={item.created_at}>
                    {new Date(item.created_at).toLocaleTimeString([], {
                      hour: "numeric",
                      minute: "2-digit",
                    })}
                  </time>
                </div>
                <div>
                  <code>{item.trace_id.slice(0, 8)}</code>
                  <span>
                    {title(item.execution_mode)} · {item.mode}
                  </span>
                  <span>{ms(item.duration_ms)}</span>
                </div>
                {item.error_class && (
                  <p>
                    {item.error_class} · {item.recovery_hint}
                  </p>
                )}
                {["pending", "running"].includes(item.status) && (
                  <p>
                    Active run · recording is available after completion or
                    Stop.
                  </p>
                )}
              </button>
            ))}
          </div>
          <div className="trace-pagination">
            <Button
              variant="outline"
              size="small"
              disabled={busy || !past.length}
              onClick={() => {
                setCursor(past.at(-1) ?? null);
                setPast(past.slice(0, -1));
              }}
            >
              Previous runs
            </Button>
            <span>20 runs per page</span>
            <Button
              variant="outline"
              size="small"
              disabled={busy || !page?.next_cursor}
              onClick={() => {
                setPast([...past, cursor]);
                setCursor(page!.next_cursor);
              }}
            >
              Next runs
            </Button>
          </div>
        </>
      ) : (
        <>
          <div className="trace-record-heading">
            <Button
              variant="ghost"
              size="small"
              onClick={() => {
                setRecording(null);
                setPlaying(false);
                setBusy(false);
                setError("");
                request.current++;
              }}
            >
              <ArrowLeft size={14} /> All recorded runs
            </Button>
            <span className="trace-status" data-status={summary!.status}>
              {summary!.status}
            </span>
          </div>
          <h3 className="trace-title">
            {title(summary!.decision ?? summary!.response_kind)}
          </h3>
          <div className="trace-reference">
            <code>{summary!.trace_id}</code>
            <Button
              variant="ghost"
              size="icon"
              aria-label="Copy trace ID"
              onClick={() => void copy()}
            >
              <Copy size={15} />
            </Button>
          </div>
          <p className="trace-provenance">
            {title(summary!.execution_mode)} · {summary!.mode} ·{" "}
            {new Date(summary!.created_at).toLocaleString()}
          </p>
          {summary!.recovery_hint && (
            <div className="trace-recovery">
              <strong>{summary!.error_class}</strong>
              <p>{summary!.recovery_hint}</p>
              {summary!.retry_of && (
                <p>
                  Retry of <code>{summary!.retry_of}</code>
                </p>
              )}
            </div>
          )}
          <div className="metric-grid trace-metrics">
            <div>
              <span>Execution duration</span>
              <strong>{ms(summary!.duration_ms)}</strong>
              <small>
                {summary!.timing_source} · run start to terminal event
              </small>
            </div>
            <div>
              <span>Provider-reported usage</span>
              <strong>
                {summary!.usage_source === "provider"
                  ? `${summary!.input_tokens ?? "—"} in / ${summary!.output_tokens ?? "—"} out`
                  : "Unavailable"}
              </strong>
              <small>
                Paid-rate comparison:{" "}
                {summary!.paid_rate_estimate_usd == null
                  ? "unavailable"
                  : `$${summary!.paid_rate_estimate_usd.toFixed(6)}`}{" "}
                · not spending
              </small>
            </div>
          </div>
          {summary!.legacy_wall_ms != null && (
            <p className="fine-print">
              Historical wall-clock run field: {ms(summary!.legacy_wall_ms)}. It
              uses a different boundary and is excluded from the monotonic
              latency distribution.
            </p>
          )}
          <div className="trace-evidence">
            <h4>Verified source references</h4>
            {summary!.sources.length ? (
              summary!.sources.map((source) => (
                <button
                  className="agent-source"
                  key={`${source.id}:${source.version}`}
                  onClick={() => onSource(source.id, source.version)}
                >
                  <FileText size={14} />
                  {source.id} · v{source.version}
                  <small>{source.checksum.slice(0, 8)}</small>
                </button>
              ))
            ) : (
              <p>No currently authorized canonical sources recorded.</p>
            )}
          </div>
          <div className="trace-playback">
            <div>
              <Button
                size="small"
                disabled={busy || !recording.events.length}
                onClick={() => {
                  if (position === recording.events.length - 1) setPosition(0);
                  setPlaying(!playing);
                }}
              >
                {playing ? <Pause size={14} /> : <Play size={14} />}
                {playing ? "Pause replay" : "Play recording"}
              </Button>
              <label>
                Event {selected?.sequence ?? "—"} /{" "}
                {recording.snapshot_sequence}
                <input
                  type="range"
                  aria-label="Seek recorded event"
                  min={0}
                  max={Math.max(0, recording.events.length - 1)}
                  value={position}
                  disabled={busy || !recording.events.length}
                  onChange={(e) => {
                    setPlaying(false);
                    setPosition(Number(e.target.value));
                  }}
                />
              </label>
            </div>
            <p>
              Local playback · current page only · no SSE recovery connection
            </p>
          </div>
          <div
            className="trace-waterfall"
            aria-label="Recorded event waterfall"
          >
            {recording.events.map((event, index) => {
              const total = Math.max(
                1,
                summary!.duration_ms ??
                  recording.events.at(-1)?.trace?.elapsed_ms ??
                  1,
              );
              const elapsed = event.trace?.elapsed_ms;
              const duration = event.trace?.duration_ms;
              return (
                <button
                  key={event.sequence}
                  aria-pressed={index === position}
                  className={`trace-event ${index === position ? "current" : ""}`}
                  onClick={() => {
                    setPlaying(false);
                    setPosition(index);
                  }}
                >
                  <span className="trace-event-sequence">{event.sequence}</span>
                  <span className="trace-event-label">
                    {event.label}
                    <small>
                      {event.tool
                        ? `Tool attempt ${event.attempt}`
                        : event.type}
                    </small>
                  </span>
                  <span className="trace-timing">
                    <span>
                      {elapsed == null ? "Unavailable" : `${elapsed} ms`}
                    </span>
                    {elapsed != null && (
                      <span className="trace-track">
                        <i
                          style={{
                            left: `${Math.min(100, (Math.max(0, elapsed - (duration ?? 0)) / total) * 100)}%`,
                            width: `${Math.max(1, Math.min(100, ((duration ?? 0) / total) * 100))}%`,
                          }}
                        />
                      </span>
                    )}
                  </span>
                </button>
              );
            })}
          </div>
          {selected && (
            <details className="prompt-trace" open>
              <summary>Selected event metadata</summary>
              <dl className="detail-list">
                <dt>Type / sequence</dt>
                <dd>
                  {selected.type} / {selected.sequence}
                </dd>
                <dt>Wall-clock timestamp</dt>
                <dd>{new Date(selected.timestamp).toLocaleString()}</dd>
                <dt>Elapsed / span duration</dt>
                <dd>
                  {ms(selected.trace?.elapsed_ms)} /{" "}
                  {ms(selected.trace?.duration_ms)}
                </dd>
                <dt>Span / parent</dt>
                <dd className="mono">
                  {selected.trace?.span_id ?? "Not recorded"}
                  <br />
                  {selected.trace?.parent_span_id ?? "Root or unavailable"}
                </dd>
                <dt>Authorization</dt>
                <dd>
                  {title(selected.trace?.authorization ?? "not recorded")}
                </dd>
                <dt>Provider status</dt>
                <dd>
                  {title(selected.trace?.provider_status ?? "not recorded")}
                </dd>
              </dl>
            </details>
          )}
          <div className="trace-pagination">
            <Button
              size="small"
              variant="outline"
              disabled={busy || !eventPast.length}
              onClick={() => {
                const previous = eventPast.at(-1)!;
                setEventPast(eventPast.slice(0, -1));
                void open(summary!.trace_id, previous, false);
              }}
            >
              Previous events
            </Button>
            <span>At most 100 events in memory</span>
            <Button
              size="small"
              variant="outline"
              disabled={busy || recording.next_after == null}
              onClick={() => {
                setEventPast([...eventPast, after]);
                void open(summary!.trace_id, recording.next_after!, false);
              }}
            >
              Next events
            </Button>
          </div>
          <div className="trace-export">
            <Button
              variant="outline"
              size="small"
              disabled={busy}
              onClick={() => void download("json")}
            >
              <Download size={14} /> Summary JSON
            </Button>
            <Button
              variant="outline"
              size="small"
              disabled={busy}
              onClick={() => void download("csv")}
            >
              <Download size={14} /> Summary CSV
            </Button>
            <Button
              variant="ghost"
              size="small"
              disabled={busy}
              onClick={() => setSandbox(true)}
            >
              Reproduce in fresh offline sandbox
            </Button>
          </div>
          <p className="fine-print">
            {recording.safety} Export contains only the sanitized run summary.
            Historical events without monotonic metadata remain unavailable
            rather than estimated.
          </p>
        </>
      )}
      {sandbox && (
        <Modal
          title="Start a fresh offline reproduction?"
          onClose={() => setSandbox(false)}
        >
          <p className="modal-description">
            Open a new deterministic public-policy fixture with a new simulation
            run ID. It starts from fresh local state, uses no original messages
            or private data, and executes no model, account tool or server
            write. It demonstrates the public policy flow rather than
            reproducing provider behavior.
          </p>
          <div className="modal-actions">
            <Button variant="outline" onClick={() => setSandbox(false)}>
              Keep recording
            </Button>
            <Button
              onClick={() =>
                location.assign(
                  `/?mode=fixture&simulation=${crypto.randomUUID()}`,
                )
              }
            >
              Start new offline simulation
            </Button>
          </div>
        </Modal>
      )}
    </div>
  );
}
