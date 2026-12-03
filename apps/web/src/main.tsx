import React, { useEffect, useId, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  AudioLines,
  BookOpen,
  Check,
  CheckCheck,
  ChevronDown,
  CircleHelp,
  Clock3,
  Code2,
  Database,
  FileText,
  Headphones,
  Layers3,
  LoaderCircle,
  MessageSquare,
  Mic,
  Plus,
  RotateCcw,
  Send,
  ShieldCheck,
  SlidersHorizontal,
  X,
} from "lucide-react";
import "@fontsource/dm-sans/400.css";
import "@fontsource/dm-sans/500.css";
import "@fontsource/dm-sans/600.css";
import "@fontsource/dm-sans/700.css";
import { Button } from "./components/ui/button";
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
import "./style.css";
import { useChat } from "./use-chat";
import { useVoice } from "./use-voice";
import { AccountControls } from "./account-controls";
import type { Capabilities, StartBody } from "./api";

const LAST_SESSION = "supportloop.session.v1";
const PENDING = "supportloop.pending.v1";

function SignalWave({ values, label }: { values: number[]; label: string }) {
  const padded = [...Array(Math.max(0, 60 - values.length)).fill(0), ...values];
  const points = padded
    .map((v, i) => `${(i * 240) / 59},${30 - Math.min(1, v / 0.3) * 27}`)
    .join(" ");
  return (
    <svg
      className="signal-wave"
      viewBox="0 0 240 60"
      role="img"
      aria-label={label}
    >
      <line x1="0" y1="30" x2="240" y2="30" stroke="#d4d2e2" />
      <polyline
        points={points}
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
      />
    </svg>
  );
}

function Modal({
  title,
  children,
  onClose,
  wide = false,
}: {
  title: string;
  children: React.ReactNode;
  onClose: () => void;
  wide?: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const label = useId();
  useEffect(() => {
    const dialog = ref.current!;
    const opener =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;
    dialog.showModal();
    return () => {
      dialog.close();
      if (opener?.isConnected) opener.focus();
    };
  }, []);
  return (
    <dialog
      ref={ref}
      className={wide ? "modal modal-wide" : "modal"}
      aria-labelledby={label}
      onKeyDown={(event) => {
        if (event.key !== "Tab") return;
        const controls = Array.from(
          ref.current!.querySelectorAll<HTMLElement>(
            'button:not([disabled]), a[href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), summary, [tabindex="0"]',
          ),
        ).filter((el) => el.getClientRects().length > 0);
        const first = controls[0],
          last = controls[controls.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last?.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first?.focus();
        }
      }}
      onCancel={onClose}
      onClose={onClose}
      onClick={(e) => {
        if (e.target === ref.current) onClose();
      }}
    >
      <div className="modal-header">
        <h2 id={label}>{title}</h2>
        <Button
          variant="ghost"
          size="icon"
          aria-label="Close dialog"
          onClick={onClose}
        >
          <X size={20} />
        </Button>
      </div>
      {children}
    </dialog>
  );
}

function App() {
  const [session, setSession] = useState<Session | null>(null);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [draft, setDraft] = useState("");
  const [capabilities, setCapabilities] = useState<Capabilities | null>(null);
  const [failureMode, setFailureMode] =
    useState<StartBody["failure_mode"]>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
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
  const messageList = useRef<HTMLDivElement>(null);
  const inspectButton = useRef<HTMLButtonElement>(null);
  const diagnosticsPanel = useRef<HTMLElement>(null);

  function accept(value: Session) {
    setSession(value);
    localStorage.setItem(LAST_SESSION, value.id);
  }

  const chat = useChat(session, accept, (text) => {
    setDraft((current) => (current.trim() === text ? "" : current));
  });

  const voice = useVoice(session, accept);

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
    const list = messageList.current;
    if (!list) return;
    list.scrollTo({
      top: session?.messages.length || chat.live ? list.scrollHeight : 0,
      behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches
        ? "auto"
        : "smooth",
    });
  }, [session?.messages.length, chat.live?.text]);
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

  function save() {
    if (!session || !draft.trim() || pending || chat.running || chat.paused)
      return;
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

  const disabled = loading || busy || !!pending || !session || chat.starting;
  return (
    <div className="workspace">
      <a className="skip-link" href="#main-content">
        Skip to conversation
      </a>
      <aside className="sidebar">
        <a className="brand" href="/" aria-label="SupportLoop home">
          <span className="brand-icon">
            <Layers3 size={24} />
          </span>
          SupportLoop
        </a>
        <div className="workspace-name">
          <span className="workspace-avatar">L</span>
          <div>
            <strong>LoopDesk</strong>
            <small>Support workspace</small>
          </div>
          <span className="demo-tag">Demo</span>
        </div>
        <nav aria-label="Workspace">
          <button
            className="nav-item active"
            onClick={() => setPanel(null)}
            aria-current="page"
          >
            <MessageSquare size={19} />
            Conversation
          </button>
          <button className="nav-item" onClick={() => setPanel("knowledge")}>
            <BookOpen size={19} />
            Knowledge
          </button>
          <button className="nav-item" onClick={() => setPanel("details")}>
            <Database size={19} />
            Session details
          </button>
        </nav>
        <div className="sidebar-section">
          <div className="section-label">Current session</div>
          <button className="session-item" onClick={() => setPanel("details")}>
            <span className="session-bullet" />
            <span>{session?.scenario.title ?? "Connecting…"}</span>
          </button>
        </div>
        <div className="sidebar-bottom">
          <div className="privacy-note">
            <ShieldCheck size={20} />
            <div>
              <strong>A space to try things</strong>
              <p>Fictional accounts. Simulated support actions.</p>
            </div>
          </div>
          <button className="nav-item" onClick={() => setPanel("help")}>
            <CircleHelp size={19} />
            About this demo
          </button>
          <div className="profile">
            <div className="profile-avatar">G</div>
            <div>
              <strong>Guest visitor</strong>
              <small>Private demo session</small>
            </div>
          </div>
        </div>
      </aside>

      <main className="main" id="main-content" tabIndex={-1}>
        <header className="topbar">
          <div className="breadcrumb">
            <span>Workspace</span>
            <span className="slash">/</span>
            <strong>Conversation</strong>
          </div>
          <div className="topbar-actions">
            <span
              role="status"
              className={session ? "connection" : "connection waiting"}
            >
              <span />
              {session
                ? "Session loaded"
                : loading
                  ? "Connecting"
                  : "Connection unavailable"}
            </span>
            <Button
              variant="outline"
              size="small"
              onClick={() => setDiagnostics((v) => !v)}
              ref={inspectButton}
              aria-expanded={diagnostics}
              aria-controls="session-diagnostics"
            >
              <Code2 size={16} />
              <span>Inspect</span>
            </Button>
          </div>
        </header>
        <div className="conversation-header">
          <div>
            <div className="eyebrow">LOOPDESK SUPPORT</div>
            <h1>Your support, in one place.</h1>
            <p>
              Keep the conversation going, with context that stays with you.
            </p>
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
              ? "Cited policies and simulated account workflows are live. Live voice uses the same verified session."
              : "The model connection needs configuration. Saved messages and public guides are available."}
          </p>
        </div>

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
                  disabled={disabled}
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
              <section
                className="voice-panel"
                aria-label="Live voice conversation"
              >
                <div
                  className={voice.active ? "voice-orb active" : "voice-orb"}
                >
                  <Mic size={30} />
                </div>
                <h2 role="status" aria-atomic="true">
                  {voice.status}
                </h2>
                <p>
                  Use fictional details and headphones. Each voice connection
                  lasts up to one minute. Voice focuses on verified LoopDesk
                  support. Repeat an unmatched phrase or use chat for general
                  questions.
                </p>
                <div className="voice-meters">
                  <label>
                    Microphone{" "}
                    <meter
                      aria-label="Microphone signal"
                      min={0}
                      max={0.3}
                      value={voice.input}
                    />
                  </label>
                  <label>
                    Playback{" "}
                    <meter
                      aria-label="Playback signal"
                      min={0}
                      max={0.3}
                      value={voice.output}
                    />
                  </label>
                </div>
                <div className="voice-waves">
                  <div>
                    <span>Microphone amplitude history</span>
                    <SignalWave
                      values={voice.inputWave}
                      label="Microphone RMS waveform"
                    />
                  </div>
                  <div>
                    <span>Playback amplitude history</span>
                    <SignalWave
                      values={voice.outputWave}
                      label="Playback RMS waveform"
                    />
                  </div>
                </div>
                <div className="voice-actions">
                  {!voice.active ? (
                    <Button
                      disabled={disabled || !capabilities?.voice}
                      onClick={() => void voice.start()}
                    >
                      Start microphone
                    </Button>
                  ) : (
                    <>
                      <Button variant="outline" onClick={voice.interrupt}>
                        Stop response
                      </Button>
                      <Button variant="outline" onClick={voice.stop}>
                        End voice
                      </Button>
                    </>
                  )}
                  {!voice.active && capabilities?.failure_controls && (
                    <Button
                      variant="outline"
                      disabled={disabled || !capabilities.voice}
                      onClick={() => void voice.start(true)}
                    >
                      Test with synthetic speech
                    </Button>
                  )}
                </div>
                {!capabilities?.voice && (
                  <p>
                    Offline speech assets or synthesis are unavailable on this
                    server. Return to chat.
                  </p>
                )}
                <p className="voice-partial" aria-live="polite">
                  {voice.partial ||
                    (voice.active
                      ? "Waiting for speech…"
                      : "Microphone is off")}
                </p>
                {voice.final && (
                  <>
                    <p>Last recognized: {voice.final}</p>
                    <Button
                      variant="outline"
                      onClick={async () => {
                        setDraft(voice.final);
                        if (!session) return;
                        try {
                          const current = await api<Session>(
                            "/api/sessions/" + session.id,
                          );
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
                        } catch (e) {
                          setError(
                            e instanceof Error
                              ? e.message
                              : "Reload the saved session before correcting this turn.",
                          );
                        }
                      }}
                      disabled={disabled}
                    >
                      Correct in chat
                    </Button>
                  </>
                )}
                {!!voice.steps.length && (
                  <details>
                    <summary>Voice tool steps</summary>
                    {voice.steps.map((step, i) => (
                      <p key={i}>{step}</p>
                    ))}
                  </details>
                )}
                {voice.firstAudioMs !== null && (
                  <p>
                    Speech request to first scheduled audio:{" "}
                    {Math.round(voice.firstAudioMs)} ms
                  </p>
                )}
                {voice.stopMs !== null && (
                  <p>
                    Local playback queue cleared in {voice.stopMs.toFixed(1)} ms
                  </p>
                )}
                {voice.error && <p role="alert">{voice.error}</p>}
              </section>
            )}
            <div
              className="messages"
              ref={messageList}
              role="log"
              aria-label="Saved conversation and live answer"
              aria-atomic="false"
              aria-busy={busy || loading || chat.running}
              aria-live="polite"
              aria-relevant="additions text"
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
                      <br className="desktop-break" /> your fictional account
                      with verified tools.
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
              {!loading &&
                session &&
                session.messages.map((message) => (
                  <article className="message-row" key={message.id}>
                    <div
                      className={
                        message.role === "assistant"
                          ? "message-avatar assistant-avatar"
                          : "message-avatar"
                      }
                    >
                      {message.role === "assistant" ? (
                        <Headphones size={16} />
                      ) : (
                        "You"
                      )}
                    </div>
                    <div className="message-body">
                      <div className="message-meta">
                        <strong>
                          {message.role === "assistant" ? "SupportLoop" : "You"}
                        </strong>
                        <time dateTime={message.created_at}>
                          {new Date(message.created_at).toLocaleTimeString([], {
                            hour: "numeric",
                            minute: "2-digit",
                          })}
                        </time>
                      </div>
                      <p>{message.text}</p>
                      {(message.citations ?? []).map((citation) => (
                        <Button
                          key={citation.id + ":" + citation.version}
                          variant="outline"
                          size="small"
                          onClick={() =>
                            void openSource(citation.id, citation.version)
                          }
                        >
                          {citation.id} · v{citation.version} ·{" "}
                          {citation.section}
                        </Button>
                      ))}
                      <div className="message-receipt">
                        <CheckCheck size={14} />
                        {message.status === "interrupted"
                          ? "Interrupted · partial answer saved"
                          : "Saved to your session"}
                      </div>
                    </div>
                  </article>
                ))}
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
              {chat.error && session?.last_run?.status !== "failed" && (
                <div className="error-banner" role="alert">
                  <p>{chat.error}</p>
                </div>
              )}
              {chat.paused && (
                <div className="stream-reconnect">
                  <p>Your answer can be restored from saved events.</p>
                  <Button
                    variant="outline"
                    size="small"
                    onClick={chat.reconnect}
                  >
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
                    disabled || chat.running || chat.paused || voice.busy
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
                    disabled={disabled || chat.running || chat.paused}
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
                        {chat.running
                          ? "Response in progress"
                          : "Enter to send"}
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
                          disabled ||
                          chat.running ||
                          chat.paused ||
                          !draft.trim()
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
          <section
            ref={diagnosticsPanel}
            tabIndex={-1}
            className="diagnostics"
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
                  setDiagnostics(false);
                  inspectButton.current?.focus();
                }}
              >
                <X size={18} />
              </Button>
            </div>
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
                  {trace?.last_run?.usage_source ??
                    "Provider usage unavailable"}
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
                  {trace
                    ? `${trace.dispatch_budget?.reserved ?? 0} / ${trace.dispatch_budget?.limit ?? 100}`
                    : "Unavailable"}
                </strong>
                <small>
                  Text + embedding attempts · resets midnight Pacific
                </small>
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
                Policy delivery uses validated source excerpts. No text model
                was called for this answer. Embedding usage is separate.
              </p>
            )}
            {trace && (
              <details className="prompt-trace">
                <summary>Shared dispatch accounting</summary>
                <pre>{JSON.stringify(trace.dispatch_budget, null, 2)}</pre>
                <p>
                  Embedding items are separate from HTTP calls. Historical batch
                  sizes and provider quota-unit accounting are unavailable.
                  Application limits do not establish a billing ceiling;
                  provider Free settings do.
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
          </section>
        )}
      </main>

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
        <Modal title={source.title} onClose={() => setSource(null)}>
          <div className="source-meta">
            <span>{source.id}</span>
            <span>Version {source.version}</span>
            <span>
              {source.tier === "public"
                ? "Public guide"
                : "Verified account guide"}
            </span>
          </div>
          <h3 className="source-heading">{source.section}</h3>
          <blockquote>{source.text}</blockquote>
          <p className="source-note">
            Fictional LoopDesk policy · Effective {source.effective_from} · Demo
            policy clock 2026-11-28
          </p>
        </Modal>
      )}
    </div>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
