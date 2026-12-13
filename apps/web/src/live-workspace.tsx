import { useEffect, useRef, useState } from "react";

import {
  AudioLines,
  Check,
  ChevronDown,
  Clock3,
  Database,
  FileText,
  Headphones,
  Layers3,
  LoaderCircle,
  MessageSquare,
  Plus,
  RotateCcw,
  Send,
  ShieldCheck,
  SlidersHorizontal,
  X,
} from "lucide-react";
import { AccountControls } from "./account-controls";
import type { Capabilities, StartBody } from "./api";
import {
  api,
  ApiError,
  type Mode,
  type Pending,
  type Scenario,
  type Session,
  type Source,
  type Trace,
} from "./api";
import { AppShell } from "./components/app-shell";
import {
  CompletionNotice,
  SavedMessages,
  useConversationScroll,
} from "./components/conversation";
import { CustomerTicket } from "./components/customer-ticket";
import { useTicketWrite } from "./ticket-client";
import { Diagnostics } from "./components/diagnostics";
import { Modal } from "./components/modal";
import { SourceDrawer } from "./components/source-drawer";
import { Button } from "./components/ui/button";
import { VoicePanel } from "./components/voice-panel";
import {
  forgetSession,
  readHistory,
  rememberSession,
  type HistoryEntry,
} from "./history";
import { useChat } from "./use-chat";
import { useVoice } from "./use-voice";

const LAST_SESSION = "supportloop.session.v1";
const PENDING = "supportloop.pending.v1";

export function LiveWorkspace() {
  const [session, setSession] = useState<Session | null>(null);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [draft, setDraft] = useState("");
  const [capabilities, setCapabilities] = useState<Capabilities | null>(null);
  const [failureMode, setFailureMode] =
    useState<StartBody["failure_mode"]>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [ticketBusy, setTicketBusy] = useState(false);
  const ticketWriter = useTicketWrite(setTicketBusy);
  const [agentEntry, setAgentEntry] = useState(false);
  const [error, setError] = useState("");
  const [pending, setPending] = useState<Pending | null>(null);
  const [latency, setLatency] = useState<number | null>(null);
  const [panel, setPanel] = useState<
    "scenario" | "knowledge" | "details" | "help" | null
  >(null);
  const [resetScenario, setResetScenario] = useState<string | null>(null);
  const [source, setSource] = useState<Source | null>(null);
  const [trace, setTrace] = useState<Trace | null>(null);
  const [diagnostics, setDiagnostics] = useState(false);
  const lock = useRef(false);
  const [history, setHistory] = useState<HistoryEntry[]>(readHistory);
  const inspectButton = useRef<HTMLButtonElement>(null);
  const diagnosticsPanel = useRef<HTMLElement>(null);
  const drafts = useRef(new Map<string, string>());

  useEffect(() => {
    const timer = setInterval(() => setHistory(readHistory()), 60_000);
    return () => clearInterval(timer);
  }, []);

  function accept(value: Session) {
    setSession((current) =>
      current?.id === value.id && current.version > value.version
        ? current
        : value,
    );
    localStorage.setItem(LAST_SESSION, value.id);
    setHistory(rememberSession(value));
  }

  const chat = useChat(session, accept, (text) => {
    setDraft((current) => (current.trim() === text ? "" : current));
  });

  const voice = useVoice(session, accept);
  const scroll = useConversationScroll(
    session?.id,
    `${session?.messages.length}:${chat.live?.text ?? ""}`,
  );
  const historyLocked =
    loading ||
    busy ||
    !!pending ||
    ticketBusy ||
    chat.running ||
    chat.paused ||
    voice.active ||
    chat.starting;
  async function openConversation(id: string) {
    if (historyLocked) return;
    if (session) drafts.current.set(session.id, draft);
    setLoading(true);
    setError("");
    chat.detach();
    voice.stop();
    try {
      accept(await api<Session>("/api/sessions/" + id));
      setDraft(drafts.current.get(id) ?? "");
    } catch (problem) {
      if (problem instanceof ApiError && [404, 410].includes(problem.status))
        setHistory(forgetSession(id));
      setError(
        problem instanceof Error
          ? problem.message
          : "Conversation unavailable.",
      );
    } finally {
      setLoading(false);
    }
  }
  async function newConversation() {
    if (historyLocked) return;
    if (session) drafts.current.set(session.id, draft);
    setLoading(true);
    setError("");
    chat.detach();
    voice.stop();
    try {
      await startSession(session?.scenario.id ?? "D01");
      setDraft("");
    } catch (problem) {
      setError(
        problem instanceof Error
          ? problem.message
          : "Unable to create conversation.",
      );
    } finally {
      setLoading(false);
    }
  }

  async function startSession(scenarioId = "D01") {
    let requestId = sessionStorage.getItem("supportloop.create");
    if (!requestId) {
      requestId = crypto.randomUUID();
      sessionStorage.setItem("supportloop.create", requestId);
    }
    const value = await api<Session>("/api/sessions", {
      scenario_id: scenarioId,
      request_id: requestId,
    });
    sessionStorage.removeItem("supportloop.create");
    accept(value);
  }

  async function boot() {
    setLoading(true);
    setError("");
    try {
      setScenarios(await api<Scenario[]>("/api/scenarios"));
      setCapabilities(await api<Capabilities>("/api/capabilities"));
      const last = localStorage.getItem(LAST_SESSION);
      if (last) {
        try {
          accept(await api<Session>("/api/sessions/" + last));
        } catch (e) {
          if (e instanceof ApiError && [404, 410, 422].includes(e.status)) {
            localStorage.removeItem(LAST_SESSION);
            sessionStorage.removeItem(PENDING);
            await startSession();
          } else throw e;
        }
      } else await startSession();
      const saved = sessionStorage.getItem(PENDING);
      if (saved) {
        try {
          setPending(JSON.parse(saved));
        } catch {
          sessionStorage.removeItem(PENDING);
        }
      }
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "Session storage is unavailable.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void boot();
  }, []);
  useEffect(() => {
    if (!diagnostics) return;
    diagnosticsPanel.current?.focus({ preventScroll: true });
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key !== "Escape" || event.defaultPrevented) return;
      if (document.querySelector("dialog[open]")) return;
      event.preventDefault();
      setDiagnostics(false);
      inspectButton.current?.focus();
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [diagnostics]);
  useEffect(() => {
    if (!diagnostics || !session) return;
    let current = true;
    setTrace(null);
    api<Trace>(`/api/sessions/${session.id}/traces`)
      .then((value) => {
        if (current) setTrace(value);
      })
      .catch((e) => {
        if (current) setError(e.message);
      });
    return () => {
      current = false;
    };
  }, [diagnostics, session?.id, session?.version]);

  async function submit(operation: Pending) {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    setError("");
    chat.detach();
    const finishVoice = voice.suspend();
    setPending(operation);
    sessionStorage.setItem(PENDING, JSON.stringify(operation));
    const start = performance.now();
    try {
      accept(
        await api<Session>(
          `/api/sessions/${operation.sessionId}/${operation.kind}`,
          operation.body,
        ),
      );
      setLatency(Math.round(performance.now() - start));
      setPending(null);
      sessionStorage.removeItem(PENDING);
      if (operation.kind === "messages" || operation.kind === "reset")
        setDraft("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "The request failed.");
      if (e instanceof ApiError && e.status >= 400 && e.status < 500) {
        setPending(null);
        sessionStorage.removeItem(PENDING);
        if (e.status === 409) {
          try {
            accept(await api<Session>("/api/sessions/" + operation.sessionId));
          } catch {
            /* Keep the visible state and the original error for a deliberate reload. */
          }
        }
      }
    } finally {
      finishVoice();
      lock.current = false;
      setBusy(false);
    }
  }

  useEffect(() => {
    if (!session?.ticket || historyLocked) return;
    let current = true;
    const timer = setInterval(() => {
      if (document.visibilityState !== "visible") return;
      void api<Session>(`/api/sessions/${session.id}`)
        .then((value) => {
          if (current) accept(value);
        })
        .catch(() => {});
    }, 5000);
    return () => {
      current = false;
      clearInterval(timer);
    };
  }, [session?.id, !!session?.ticket, historyLocked]);

  function save() {
    if (!session || !draft.trim() || pending || chat.running || chat.paused)
      return;
    if (ticketBusy) return;
    if (session.control_mode === "human" && session.ticket) {
      void ticketWriter.write<Session>(
        `/api/sessions/${session.id}/ticket/commands`,
        {
          request_id: crypto.randomUUID(),
          expected_version: session.version,
          expected_ticket_version: session.ticket.version,
          action: "message",
          text: draft.trim(),
        },
        accept,
        async () => accept(await api<Session>(`/api/sessions/${session.id}`)),
        () => setDraft(""),
      );
      return;
    }
    chat.send(draft.trim(), failureMode);
    setFailureMode(null);
  }
  function changeMode(mode: Mode) {
    if (!session || mode === session.mode || pending || busy) return;
    void submit({
      sessionId: session.id,
      kind: "mode",
      body: {
        request_id: crypto.randomUUID(),
        expected_version: session.version,
        mode,
      },
    });
  }
  async function openSource(id: string, version?: number) {
    try {
      setSource(
        await api<Source>(
          "/api/sources/" +
            id +
            "?session_id=" +
            session?.id +
            (version ? "&version=" + version : ""),
        ),
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Source unavailable.");
    }
  }

  async function correctInChat(text: string) {
    setDraft(text);
    if (!session) return;
    try {
      const current = await api<Session>("/api/sessions/" + session.id);
      accept(current);
      await submit({
        sessionId: current.id,
        kind: "mode",
        body: {
          request_id: crypto.randomUUID(),
          expected_version: current.version,
          mode: "chat",
        },
      });
    } catch (problem) {
      setError(
        problem instanceof Error
          ? problem.message
          : "Reload the saved session before correcting this turn.",
      );
    }
  }

  const disabled =
    loading || busy || ticketBusy || !!pending || !session || chat.starting;
  return (
    <AppShell
      provenance="live"
      title="Conversation"
      history={history}
      currentId={session?.id}
      locked={historyLocked}
      onOpen={(id) => void openConversation(id)}
      onNew={() => void newConversation()}
      onTraces={
        capabilities?.recorded_traces && session
          ? () =>
              location.assign(
                `/?mode=live&workspace=traces&session=${session.id}`,
              )
          : undefined
      }
      onKnowledge={() => setPanel("knowledge")}
      onDetails={() => setPanel("details")}
      onHelp={() => setPanel("help")}
      onInspect={() => setDiagnostics((v) => !v)}
      inspectOpen={diagnostics}
      inspectRef={inspectButton}
      onAgent={
        capabilities?.human_handoff && session
          ? () => {
              setAgentEntry(true);
              document
                .getElementById("human-handoff")
                ?.scrollIntoView({ block: "nearest" });
            }
          : undefined
      }
    >
      <div className="conversation-header">
        <div>
          <div className="eyebrow">CUSTOMER WORKSPACE</div>
          <h1>Let’s get it resolved.</h1>
          <p>Clear answers. Verified sources. You stay in control.</p>
        </div>
        <Button
          variant="outline"
          onClick={() => setPanel("scenario")}
          disabled={disabled}
        >
          <SlidersHorizontal size={17} />
          Demo scenario
          <ChevronDown size={15} />
        </Button>
      </div>
      <div className="demo-banner">
        <span className="foundation-label">Fictional support demo</span>
        <p>
          {capabilities?.assistant
            ? "Live services · fictional accounts. Exact confirmation is required for every simulated action."
            : "The model is not configured. Saved sessions and available policy sources can still be explored. Try offline fixtures in Settings."}
        </p>
      </div>

      {session && capabilities?.human_handoff && (
        <div className="ticket-accessbar" id="human-handoff">
          <CustomerTicket
            key={session.id}
            session={session}
            disabled={
              disabled ||
              chat.running ||
              chat.paused ||
              voice.busy ||
              session.control_mode === "human"
            }
            onSession={accept}
            onBusy={setTicketBusy}
            openAgent={agentEntry}
            onAgentOpened={() => setAgentEntry(false)}
          />
        </div>
      )}

      <div className="content-grid">
        <section
          className={
            session?.mode === "voice"
              ? "conversation voice-conversation"
              : "conversation"
          }
          aria-label="Support conversation"
        >
          <div className="conversation-toolbar">
            <div
              className="mode-tabs"
              role="group"
              aria-label="Conversation mode"
            >
              <button
                aria-pressed={session?.mode === "chat"}
                className={session?.mode !== "voice" ? "selected" : ""}
                onClick={() => changeMode("chat")}
                disabled={disabled}
              >
                <MessageSquare size={16} />
                Chat
              </button>
              <button
                aria-pressed={session?.mode === "voice"}
                className={session?.mode === "voice" ? "selected" : ""}
                onClick={() => changeMode("voice")}
                disabled={disabled || session?.control_mode === "human"}
              >
                <AudioLines size={17} />
                Voice
              </button>
            </div>
            <span className="private-label">
              <ShieldCheck size={14} />
              Private to this browser
            </span>
          </div>

          {!loading && session?.mode === "voice" && (
            <VoicePanel
              voice={voice}
              disabled={disabled}
              capabilities={capabilities}
              onCorrect={correctInChat}
            />
          )}
          <div
            className="messages"
            ref={scroll.ref}
            onScroll={scroll.onScroll}
            role="region"
            aria-label="Saved conversation and live answer"
            aria-atomic="false"
            aria-busy={busy || loading || chat.running}
            aria-live="off"
          >
            {loading && (
              <div className="loading-state">
                <LoaderCircle className="spin" size={27} />
                <p>Opening your support session…</p>
                <small>
                  A sleeping demo server can take about a minute to wake up.
                </small>
              </div>
            )}
            {!loading && !session && (
              <div className="unavailable-state">
                <h2>Let’s reconnect.</h2>
                <p>
                  Your saved work can be restored when the server responds. A
                  sleeping demo may take about a minute.
                </p>
                <Button variant="outline" onClick={() => void boot()}>
                  Reload connection
                </Button>
              </div>
            )}
            {!loading &&
              session?.mode === "chat" &&
              session.messages.length === 0 && (
                <div className="welcome">
                  <div className="assistant-symbol">
                    <Headphones size={30} strokeWidth={1.6} />
                    <span className="sparkle">✦</span>
                  </div>
                  <h2>Let’s work through it.</h2>
                  <p>
                    Explore cited policies or review
                    <br className="desktop-break" /> your fictional account with
                    verified tools.
                  </p>
                  <div className="suggestions">
                    <button
                      onClick={() =>
                        setDraft(
                          "Write a friendly three-sentence welcome for someone trying a conversational demo.",
                        )
                      }
                      disabled={disabled}
                    >
                      <MessageSquare size={18} />
                      <span>Try a live response</span>
                      <Plus size={16} />
                    </button>
                    <button
                      onClick={() => setDraft(session.scenario.opening)}
                      disabled={disabled}
                    >
                      <Layers3 size={18} />
                      <span>Ask about this scenario</span>
                      <Plus size={16} />
                    </button>
                  </div>
                  <div className="welcome-note">
                    <Database size={13} />
                    Your messages are saved when you send them.
                  </div>
                </div>
              )}
            {!loading && session && (
              <SavedMessages
                messages={session.messages}
                onSource={(id, version) => void openSource(id, version)}
              />
            )}
            {chat.live &&
              session &&
              !session.messages.some(
                (message) => message.run_id === chat.live?.id,
              ) && (
                <article
                  className="message-row assistant-row"
                  aria-label="Live assistant answer"
                >
                  <div className="message-avatar assistant-avatar">
                    <Headphones size={16} />
                  </div>
                  <div className="message-body">
                    <div className="message-meta">
                      <strong>SupportLoop</strong>
                      <span>
                        {chat.live.reconnecting
                          ? "Reconnecting…"
                          : chat.running
                            ? "Responding…"
                            : "Connection paused"}
                      </span>
                    </div>
                    <div className="step-list" aria-label="Run steps">
                      {chat.live.steps.map((step) => (
                        <div key={step.id} className={"step " + step.status}>
                          {step.status === "started" ? (
                            <LoaderCircle className="spin" size={13} />
                          ) : step.status === "failed" ? (
                            <X size={13} />
                          ) : (
                            <Check size={13} />
                          )}
                          <span>{step.label}</span>
                        </div>
                      ))}
                    </div>
                    <p>{chat.live.text}</p>
                  </div>
                </article>
              )}
            {!loading &&
              session?.last_run?.status === "failed" &&
              !chat.running && (
                <div className="run-problem" role="status">
                  {session.last_run.failure_mode && (
                    <small>
                      Simulated{" "}
                      {session.last_run.failure_mode.replace("_", " ")}
                    </small>
                  )}
                  <p>{session.last_run.error_detail}</p>
                  <Button
                    variant="outline"
                    size="small"
                    disabled={disabled || chat.paused}
                    onClick={() => chat.retry()}
                  >
                    Retry answer
                  </Button>
                </div>
              )}
            {!loading &&
              session?.last_run?.status === "cancelled" &&
              !chat.running && (
                <div className="saved-notice">
                  <Check size={16} />
                  <p>
                    The response was stopped. Saved conversation context is
                    ready for your next message.
                  </p>
                </div>
              )}
          </div>

          <CompletionNotice messages={session?.messages ?? []} />
          {scroll.away && (
            <button className="jump-latest" onClick={scroll.latest}>
              Jump to latest ↓
            </button>
          )}
          <div className="compose-area">
            {(error || (pending && !busy)) && (
              <div className="error-banner" role="alert">
                <p>
                  {error ||
                    "A previous request is waiting for confirmation. Retry it to continue."}
                </p>
                {pending ? (
                  <Button
                    variant="outline"
                    size="small"
                    disabled={busy}
                    onClick={() => void submit(pending)}
                  >
                    Retry request
                  </Button>
                ) : (
                  <Button
                    variant="outline"
                    size="small"
                    disabled={busy}
                    onClick={() => void boot()}
                  >
                    Reload session
                  </Button>
                )}
              </div>
            )}
            {(ticketWriter.error || ticketWriter.pending) && (
              <div className="error-banner" role="alert">
                <p>
                  {ticketWriter.error ||
                    "Your message is awaiting confirmation."}
                </p>
                {ticketWriter.pending && (
                  <Button
                    variant="outline"
                    size="small"
                    disabled={ticketWriter.busy}
                    onClick={() => void ticketWriter.retry()}
                  >
                    Retry same operation
                  </Button>
                )}
              </div>
            )}
            {session?.control_mode === "human" && (
              <div className="human-control-notice" role="status">
                Simulated human support · AI replies are paused. Messages go to
                the demo agent.
              </div>
            )}
            {chat.error && session?.last_run?.status !== "failed" && (
              <div className="error-banner" role="alert">
                <p>{chat.error}</p>
              </div>
            )}
            {chat.paused && (
              <div className="stream-reconnect">
                <p>Your answer can be restored from saved events.</p>
                <Button variant="outline" size="small" onClick={chat.reconnect}>
                  Reconnect answer
                </Button>
              </div>
            )}
            {capabilities?.failure_controls && session?.mode === "chat" && (
              <div className="failure-controls">
                <label htmlFor="failure-mode">Test the next response</label>
                <select
                  id="failure-mode"
                  value={failureMode ?? ""}
                  disabled={disabled || chat.running}
                  onChange={(e) =>
                    setFailureMode(
                      (e.target.value || null) as StartBody["failure_mode"],
                    )
                  }
                >
                  <option value="">Normal response</option>
                  <option value="timeout">Simulated timeout</option>
                  <option value="rate_limit">Simulated rate limit</option>
                </select>
              </div>
            )}
            {session && (
              <AccountControls
                session={session}
                disabled={
                  disabled ||
                  chat.running ||
                  chat.paused ||
                  voice.busy ||
                  session.control_mode === "human"
                }
                onSession={accept}
                onRetry={(value) => {
                  voice.interrupt();
                  chat.retry(value);
                }}
                onConfirm={(proposal) => {
                  voice.interrupt();
                  chat.confirm(proposal);
                }}
              />
            )}
            {session?.mode !== "voice" && (
              <form
                className="composer"
                onSubmit={(e) => {
                  e.preventDefault();
                  save();
                }}
              >
                <label className="sr-only" htmlFor="message">
                  Message
                </label>
                <textarea
                  id="message"
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                  maxLength={4000}
                  rows={2}
                  placeholder="What can we help you with?"
                  disabled={
                    loading || busy || ticketBusy || !!pending || !session
                  }
                  readOnly={chat.running || chat.paused || chat.starting}
                  onKeyDown={(e) => {
                    if (
                      e.key === "Enter" &&
                      !e.shiftKey &&
                      !e.nativeEvent.isComposing
                    ) {
                      e.preventDefault();
                      save();
                    }
                  }}
                />
                <div className="composer-bottom">
                  <span>
                    <ShieldCheck size={14} />
                    Fictional details only
                  </span>
                  <div>
                    <span className="key-hint">
                      {chat.running ? "Response in progress" : "Enter to send"}
                    </span>
                    {chat.running && (
                      <Button
                        type="button"
                        variant="outline"
                        size="small"
                        disabled={!chat.live?.id}
                        onClick={() => void chat.stop()}
                      >
                        <X size={14} />
                        Stop
                      </Button>
                    )}
                    <Button
                      type="submit"
                      size="icon"
                      aria-label="Send message"
                      disabled={
                        disabled || chat.running || chat.paused || !draft.trim()
                      }
                    >
                      {busy ? (
                        <LoaderCircle size={17} className="spin" />
                      ) : (
                        <Send size={17} />
                      )}
                    </Button>
                  </div>
                </div>
              </form>
            )}
            <div className="composer-footnote">
              <span>SupportLoop for LoopDesk</span>
              <span>Anonymous sessions expire after 24 hours</span>
            </div>
          </div>
        </section>

        <aside className="context-panel" aria-label="Demo context">
          <div className="context-heading">
            <span>Session context</span>
            <span className="context-pill">Fictional</span>
          </div>
          <div className="customer-card">
            <div className="customer-avatar">
              {session?.scenario.name
                .split(" ")
                .map((v) => v[0])
                .join("") ?? "…"}
            </div>
            <h2>{session?.scenario.name ?? "Your demo account"}</h2>
            <span className="tier">{session?.scenario.tier ?? "—"} plan</span>
            <div className="customer-divider" />
            <div className="scenario-title">
              {session?.scenario.title ?? "Connecting"}
            </div>
            <p>
              {session?.scenario.description ??
                "Your session context will appear here."}
            </p>
            <Button
              variant="ghost"
              size="small"
              onClick={() => setPanel("scenario")}
              disabled={disabled}
            >
              Change scenario
              <ChevronDown size={14} />
            </Button>
          </div>
          <div className="context-block">
            <h3>Public support guides</h3>
            <button
              className="document-link"
              onClick={() => void openSource("BILL-1")}
            >
              <span className="document-icon">
                <FileText size={17} />
              </span>
              <span>
                <strong>Billing & refunds</strong>
                <small>Post-cancellation charges</small>
              </span>
            </button>
            <button
              className="document-link"
              onClick={() => void openSource("GUIDE-1")}
            >
              <span className="document-icon">
                <FileText size={17} />
              </span>
              <span>
                <strong>Plans & features</strong>
                <small>Workspace exports</small>
              </span>
            </button>
          </div>
          <div className="context-block session-status">
            <h3>Session activity</h3>
            <div>
              <Database size={16} />
              <span>
                {session
                  ? `${session.messages.length} message${session.messages.length === 1 ? "" : "s"} saved`
                  : "Waiting for storage"}
              </span>
            </div>
            <div>
              <Clock3 size={16} />
              <span>
                {session
                  ? "Context available on reload"
                  : "Connecting to your session"}
              </span>
            </div>
          </div>
          <button
            className="reset-link"
            onClick={() => setResetScenario(session?.scenario.id ?? "D01")}
            disabled={disabled}
          >
            <RotateCcw size={15} />
            Reset this demo
          </button>
        </aside>
      </div>

      {diagnostics && (
        <Diagnostics
          trace={trace}
          sessionId={session?.id}
          recordingsEnabled={capabilities?.recorded_traces === true}
          onSource={(id, version) => void openSource(id, version)}
          chat={chat}
          latency={latency}
          panelRef={diagnosticsPanel}
          onClose={() => {
            setDiagnostics(false);
            inspectButton.current?.focus();
          }}
        />
      )}
      {panel === "scenario" && (
        <Modal
          title="Choose a demo scenario"
          wide
          onClose={() => setPanel(null)}
        >
          <p className="modal-description">
            Each scenario has a fictional account. Switching starts fresh in
            this session.
          </p>
          <div className="scenario-list">
            {scenarios.map((item) => (
              <button
                key={item.id}
                className={
                  session?.scenario.id === item.id
                    ? "scenario-option current"
                    : "scenario-option"
                }
                disabled={disabled}
                onClick={() => {
                  setPanel(null);
                  setResetScenario(item.id);
                }}
              >
                <span className="scenario-option-icon">
                  <MessageSquare size={19} />
                </span>
                <span>
                  <strong>{item.title}</strong>
                  <small>
                    {item.name} · {item.tier}
                  </small>
                  <p>{item.description}</p>
                </span>
                {session?.scenario.id === item.id && <Check size={19} />}
              </button>
            ))}
          </div>
        </Modal>
      )}
      {resetScenario && (
        <Modal
          title={
            resetScenario === session?.scenario.id
              ? "Reset this demo?"
              : "Switch demo scenario?"
          }
          onClose={() => setResetScenario(null)}
        >
          <p className="modal-description">
            This clears the messages and restores the fictional account in this
            session. Other visitors keep their conversations.
          </p>
          <div className="modal-actions">
            <Button variant="outline" onClick={() => setResetScenario(null)}>
              Keep conversation
            </Button>
            <Button
              disabled={disabled}
              onClick={() => {
                if (session)
                  void submit({
                    sessionId: session.id,
                    kind: "reset",
                    body: {
                      request_id: crypto.randomUUID(),
                      expected_version: session.version,
                      scenario_id: resetScenario as "D01",
                    },
                  });
                setResetScenario(null);
              }}
            >
              Reset session
            </Button>
          </div>
        </Modal>
      )}
      {panel === "knowledge" && (
        <Modal title="Public support guides" onClose={() => setPanel(null)}>
          <p className="modal-description">
            Explore the sample LoopDesk policies available to every demo
            visitor.
          </p>
          <button
            className="knowledge-option"
            onClick={() => void openSource("BILL-1")}
          >
            <FileText size={20} />
            <span>
              Billing & refunds<small>Version 1 · Public</small>
            </span>
          </button>
          <button
            className="knowledge-option"
            onClick={() => void openSource("GUIDE-1")}
          >
            <FileText size={20} />
            <span>
              Plans & features<small>Version 1 · Public</small>
            </span>
          </button>
        </Modal>
      )}
      {panel === "details" && (
        <Modal title="Your session" onClose={() => setPanel(null)}>
          {session ? (
            <>
              <p className="modal-description">
                This browser owns the session through a private cookie. Your
                saved messages and scenario are restored on reload.
              </p>
              <dl className="detail-list">
                <dt>Session reference</dt>
                <dd className="mono">{session.id}</dd>
                <dt>Created</dt>
                <dd>{new Date(session.created_at).toLocaleString()}</dd>
                <dt>Expires</dt>
                <dd>{new Date(session.expires_at).toLocaleString()}</dd>
                <dt>Saved messages</dt>
                <dd>{session.messages.length}</dd>
                <dt>Mode</dt>
                <dd>{session.mode}</dd>
              </dl>
            </>
          ) : (
            <p className="modal-description">
              Connect to session storage to view your session.
            </p>
          )}
        </Modal>
      )}
      {panel === "help" && (
        <Modal title="About SupportLoop" onClose={() => setPanel(null)}>
          <p className="modal-description">
            SupportLoop is a support assistant demo for fictional software
            company LoopDesk. This demo saves your messages and keeps each
            visitor’s scenario separate.
          </p>
          <div className="help-copy">
            <p>
              General model conversations and cited public policies are live.
              Simulated account workflows and live voice share the same verified
              context and exact confirmation controls.
            </p>
            <p>
              Use fictional details. Scenario decisions use the fixed demo date
              November 28, 2026. Sessions expire after 24 hours; scheduled
              cleanup removes expired records with a seven-day maximum.
              Microphone audio is processed in memory and is not stored.
            </p>
          </div>
        </Modal>
      )}
      {source && (
        <SourceDrawer source={source} onClose={() => setSource(null)} />
      )}
    </AppShell>
  );
}
