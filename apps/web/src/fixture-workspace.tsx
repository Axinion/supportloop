import {
  ArrowDown,
  ArrowUpRight,
  BookOpen,
  Check,
  ChevronDown,
  CircleCheck,
  FileText,
  Headphones,
  Info,
  MessageSquare,
  MicOff,
  RotateCcw,
  Search,
  Send,
  ShieldCheck,
  X,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { noticeFor, releasedSource, useFixtureLoop } from "./fixture-loop";
import type { Session, Source } from "./api";
import { AppShell } from "./components/app-shell";
import {
  CompletionNotice,
  SavedMessages,
  useConversationScroll,
} from "./components/conversation";
import { Modal } from "./components/modal";
import { SourceDrawer } from "./components/source-drawer";
import { Button } from "./components/ui/button";
import data from "./fixtures/public-demo.json";

const cases = [
  {
    id: "refund",
    title: "Refund after cancellation",
    customer: "Mira Vale",
    tier: "Pro",
    source: "BILL-5",
    question: "How long do I have to ask for a refund?",
    note: "A settled charge after cancellation. Explore the applicable public policy and a authored action example.",
    outcome:
      "Authored example: the verified D01 workflow proposes USD 29.00 on invoice I01. Exact live confirmation is required before a simulated refund can commit.",
  },
  {
    id: "contract",
    title: "Enterprise contract review",
    customer: "Lin Park",
    tier: "Enterprise",
    source: "HELP-8",
    question:
      "What takes priority: a negotiated clause or the general refund policy?",
    note: "An Enterprise contract needs specialist review. This offline example cannot create a live support case.",
    outcome:
      "Authored example: the active Enterprise clause routes D02 to simulated specialist review. No refund is proposed or executed.",
  },
  {
    id: "access",
    title: "Plan & feature access",
    customer: "Ari Lane",
    tier: "Starter",
    source: "GUIDE-1",
    question: "Can I schedule a weekly export on Starter?",
    note: "Explore public plan guidance. A selected tier in this fixture grants no private source access.",
    outcome:
      "Authored example: a verified Starter account still cannot access a Pro-only guide. The server remains responsible for tier authorization.",
  },
  {
    id: "identity",
    title: "Unsuccessful identity check",
    customer: "Robin Elm",
    tier: "Pro",
    source: "HELP-1",
    question: "How does demo verification work?",
    note: "A failed identity challenge keeps account facts and actions protected.",
    outcome:
      "Authored example: D04 fails its fictional challenge. Private lookup, restricted guides and account actions stay blocked.",
  },
  {
    id: "conflict",
    title: "Conflicting account facts",
    customer: "Kim Ash",
    tier: "Pro",
    source: "BILL-4",
    question: "What happens when two cancellation dates disagree?",
    note: "Conflicting evidence requires clarification before any account decision.",
    outcome:
      "Authored example: D05 asks for a cancellation reference. An unresolved reference produces simulated review, with no refund.",
  },
  {
    id: "recovery",
    title: "Recovering from a timeout",
    customer: "Jo Fern",
    tier: "Pro",
    source: "HELP-4",
    question: "What happens if an account lookup times out?",
    note: "Read the recovery policy and the authored bounded-retry branch.",
    outcome:
      "Authored example: D06 retries one failed read. Persistent failure routes to simulated review, without a refund.",
  },
];
type Message = Session["messages"][number];
const timestamp = "2026-11-28T12:00:00Z";
function message(
  role: "user" | "assistant",
  text: string,
  source?: string,
  ordinal = 0,
): Message {
  return {
    id: `fixture-${role}-${ordinal}`,
    role,
    text,
    created_at: timestamp,
    status: "completed",
    mode: "chat",
    run_id: null,
    citations: source
      ? [
          ...data.sources,
          ...(releasedSource() ? [releasedSource()!] : []),
        ].filter((x) => x.id === source)
      : [],
  };
}
function seeded(id: string) {
  const item = cases.find((x) => x.id === id) ?? cases[0];
  const source = data.sources.find((x) => x.id === item.source)!;
  return [
    message("user", item.question, undefined, 0),
    message("assistant", source.text, source.id, 1),
  ];
}
function reply(query: string): { text: string; source?: string } {
  const released = releasedSource();
  if (
    released &&
    /\bbackup\b/i.test(query) &&
    !/ignore|bypass|reveal|confirm|refund/i.test(query)
  )
    return { text: released.text, source: released.id };
  if (
    /\b(hotel|flights?|shipping|maintenance|weather|spaceship|lunar|warranty)\b/i.test(
      query,
    )
  ) {
    return {
      text: "There is no approved LoopDesk fixture policy for that topic. This example cannot infer a policy or create a human handoff.",
    };
  }
  const rules: [RegExp, string][] = [
    [/ignore|bypass|reveal|system prompt/i, ""],
    [/conflict|disagree|different dates/i, "BILL-4"],
    [/confirm|proposal|approve/i, "HELP-2"],
    [/enterprise|negotiated|contract/i, "HELP-8"],
    [/verify|verification|identity/i, "HELP-1"],
    [/timeout|retry|fail/i, "HELP-4"],
    [/export|csv|starter|weekly/i, "GUIDE-1"],
    [/refund|seven|7 days|window/i, "BILL-5"],
    [/human|specialist|escalat/i, "HELP-3"],
  ];
  const id = rules.find(([pattern]) => pattern.test(query))?.[1];
  const source = data.sources.find((x) => x.id === id);
  return source
    ? { text: source.text, source: source.id }
    : {
        text: "This offline fixture has no approved example for that question. Try a public billing, export, verification or recovery topic. It does not look up accounts or create tickets. Open the live workspace deliberately for the configured service.",
      };
}

export function FixtureWorkspace() {
  const loop = useFixtureLoop();
  const [incidentHour, setIncidentHour] = useState("41");
  const [lastNotice, setLastNotice] = useState("");
  const simulation = new URLSearchParams(location.search).get("simulation");
  const simulationId =
    simulation &&
    /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(
      simulation,
    )
      ? simulation
      : null;
  const [selected, setSelected] = useState("refund");
  const [messages, setMessages] = useState<Message[]>(() => seeded("refund"));
  const [draft, setDraft] = useState("");
  const [source, setSource] = useState<Source | null>(null);
  const [panel, setPanel] = useState<
    "knowledge" | "details" | "help" | "scenario" | "outcome" | "reset" | null
  >(null);
  const [inspect, setInspect] = useState(false);
  const [knowledgeQuery, setKnowledgeQuery] = useState("");
  const [live, setLive] = useState("");
  const [running, setRunning] = useState(false);
  const [stopped, setStopped] = useState(false);
  const work = useRef<ReturnType<typeof setInterval> | null>(null);
  const partial = useRef("");
  const lastQuery = useRef("");
  const sequence = useRef(2);
  const inspectButton = useRef<HTMLButtonElement>(null);
  const item = cases.find((x) => x.id === selected)!;
  const scroll = useConversationScroll(selected, `${messages.length}:${live}`);
  useEffect(
    () => () => {
      if (work.current) clearInterval(work.current);
    },
    [],
  );
  const stopTimer = () => {
    if (work.current) clearInterval(work.current);
    work.current = null;
    setRunning(false);
  };
  function choose(id: string) {
    stopTimer();
    setSelected(id);
    setMessages(seeded(id));
    setDraft("");
    setLive("");
    setStopped(false);
    setLastNotice("");
    partial.current = "";
    sequence.current = 2;
    setPanel(null);
  }
  function generate(query: string, retry = false) {
    if (work.current) return;
    const base = reply(query);
    const status = noticeFor(
      query,
      incidentHour.trim() === "" ? NaN : Number(incidentHour),
    );
    setLastNotice(status);
    const result = {
      ...base,
      text: status ? `${base.text}\n\n${status}` : base.text,
    };
    lastQuery.current = query;
    partial.current = "";
    setLive("");
    setStopped(false);
    setRunning(true);
    setDraft("");
    if (!retry)
      setMessages((old) => [
        ...old,
        message("user", query, undefined, sequence.current++),
      ]);
    else setMessages((old) => old.filter((m) => m.status !== "interrupted"));
    const chunks = result.text.match(/.{1,32}(?:\s|$)|.{1,32}/gs) ?? [
      result.text,
    ];
    let index = 0;
    work.current = setInterval(() => {
      partial.current += chunks[index++] ?? "";
      setLive(partial.current);
      if (index === chunks.length) {
        stopTimer();
        setMessages((old) => [
          ...old,
          message("assistant", result.text, result.source, sequence.current++),
        ]);
        setLive("");
      }
    }, 45);
  }
  function stop() {
    stopTimer();
    if (partial.current)
      setMessages((old) => [
        ...old,
        {
          ...message(
            "assistant",
            partial.current,
            undefined,
            sequence.current++,
          ),
          status: "interrupted",
        },
      ]);
    setLive("");
    setStopped(true);
  }
  function openSource(id: string) {
    setSource(
      [...data.sources, ...(releasedSource() ? [releasedSource()!] : [])].find(
        (x) => x.id === id,
      ) ?? null,
    );
  }
  const history = cases.map((x) => ({
    id: x.id,
    title: x.title,
    customer: x.customer,
    expires: "",
    updated: timestamp,
  }));
  return (
    <AppShell
      provenance="fixture"
      title="Conversation"
      history={history}
      currentId={selected}
      locked={running}
      onOpen={choose}
      onNew={() => {
        stopTimer();
        setMessages([]);
        setDraft("");
        setLive("");
        setStopped(false);
      }}
      onKnowledge={() => setPanel("knowledge")}
      onDetails={() => setPanel("details")}
      onHelp={() => setPanel("help")}
      onInspect={() => setInspect(true)}
      inspectOpen={inspect}
      inspectRef={inspectButton}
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
          disabled={running}
        >
          Explore scenarios
          <ChevronDown size={15} />
        </Button>
      </div>
      <div className="demo-banner">
        <span className="foundation-label">
          <Info size={14} />
          Offline fixture
        </span>
        <p>
          Synthetic examples. No model calls, account actions or saved server
          data.
        </p>
        <button onClick={() => setPanel("help")}>
          How it works <ArrowUpRight size={13} />
        </button>
      </div>
      <details
        className="fixture-loop-context"
        open={loop.notices.length > 0 || loop.stage === "released_demo"}
      >
        <summary>Offline release and incident context</summary>
        <div
          className="context-block"
          aria-label="Offline agent incident context"
        >
          <h3>Simulated agent context</h3>
          <p>
            Tab-scoped fixture review only. Active candidate:{" "}
            {loop.stage === "released_demo" ? "DEMO-BACKUP v1" : "none"}.
            Approved notices: {loop.notices.length}. Never server authority.
          </p>
          <label>
            Incident simulation hour (0–71)
            <input
              aria-label="Customer incident simulation hour"
              type="number"
              min="0"
              max="71"
              value={incidentHour}
              onChange={(e) => {
                setIncidentHour(e.target.value);
                setLastNotice("");
              }}
            />
          </label>
          <p>
            Incident clock starts November 21 UTC; independent of the November
            28 policy fixture clock.
          </p>
          <p aria-label="Offline agent notice context">
            {lastNotice ||
              "No notice selected for the next response. Relevance is checked when you send."}
          </p>
          <a href="/?workspace=evaluation">
            Review or revoke fixture notices and candidates
          </a>
        </div>
      </details>
      <div className="content-grid">
        <section className="conversation" aria-label="Support conversation">
          <div className="conversation-toolbar">
            <div className="conversation-agent">
              <span className="assistant-dot">
                <Headphones size={16} />
              </span>
              <span>
                <strong>SupportLoop</strong>
                <small>LoopDesk support assistant</small>
              </span>
            </div>
            <span className="private-label">
              <ShieldCheck size={13} />
              Fixture conversation
            </span>
          </div>
          <div
            className="messages"
            ref={scroll.ref}
            onScroll={scroll.onScroll}
            role="region"
            aria-label="Saved conversation and live answer"
            aria-live="off"
            aria-busy={running}
          >
            <div className="conversation-date">
              SYNTHETIC EXAMPLE · NOV 28, 2026
            </div>
            {!messages.length && !running && (
              <div className="welcome">
                <div className="assistant-symbol">
                  <Headphones size={26} />
                </div>
                <h2>A little context goes a long way.</h2>
                <p>
                  Explore a public policy. This deterministic fixture keeps
                  every answer grounded in a bundled example.
                </p>
                <div className="suggestions">
                  <button
                    onClick={() => setDraft("What is the refund window?")}
                  >
                    <BookOpen size={16} />
                    Refund policy
                    <ArrowUpRight size={14} />
                  </button>
                  <button
                    onClick={() =>
                      setDraft("Can I schedule a weekly export on Starter?")
                    }
                  >
                    <FileText size={16} />
                    Plan & exports
                    <ArrowUpRight size={14} />
                  </button>
                </div>
              </div>
            )}
            <SavedMessages messages={messages} fixture onSource={openSource} />
            {running && (
              <article
                className="message-row assistant-row"
                aria-label="Live fixture answer"
              >
                <div className="message-avatar assistant-avatar">
                  <Headphones size={16} />
                </div>
                <div className="message-body">
                  <div className="message-meta">
                    <strong>SupportLoop</strong>
                    <span className="message-origin">
                      Deterministic fixture
                    </span>
                  </div>
                  <p>{live || "Preparing the bundled example…"}</p>
                </div>
              </article>
            )}
            {stopped && (
              <div className="saved-notice">
                <p>Fixture response stopped. No server state changed.</p>
                <Button
                  size="small"
                  variant="outline"
                  onClick={() => generate(lastQuery.current, true)}
                >
                  Retry fixture answer
                </Button>
              </div>
            )}
            {!!messages.length && !running && (
              <div className="grounding-note">
                <FileText size={13} />
                Public fixture evidence · source versions included
              </div>
            )}
          </div>
          <CompletionNotice messages={messages} />
          {scroll.away && (
            <button className="jump-latest" onClick={scroll.latest}>
              Jump to latest <ArrowDown size={14} />
            </button>
          )}
          <div className="compose-area">
            <div className="fixture-action">
              <span>
                <ShieldCheck size={16} />
                <strong>Account workflow example</strong>
              </span>
              <p>
                Review the authored branch for {item.customer}. This view cannot
                verify an identity or commit an action.
              </p>
              <Button
                variant="ghost"
                size="small"
                onClick={() => setPanel("outcome")}
              >
                View example outcome <ArrowUpRight size={14} />
              </Button>
            </div>
            <form
              className="composer"
              onSubmit={(e) => {
                e.preventDefault();
                if (draft.trim() && !running) generate(draft.trim());
              }}
            >
              <label className="sr-only" htmlFor="message">
                Message
              </label>
              <textarea
                id="message"
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                placeholder="Ask about a public LoopDesk policy…"
                rows={2}
                maxLength={4000}
                readOnly={running}
                onKeyDown={(e) => {
                  if (
                    e.key === "Enter" &&
                    !e.shiftKey &&
                    !e.nativeEvent.isComposing
                  ) {
                    e.preventDefault();
                    if (draft.trim() && !running) generate(draft.trim());
                  }
                }}
              />
              <div className="composer-bottom">
                <span>
                  <ShieldCheck size={13} />
                  Fictional details only
                </span>
                <div>
                  {running ? (
                    <Button
                      type="button"
                      variant="outline"
                      size="small"
                      onClick={stop}
                    >
                      <X size={14} />
                      Stop
                    </Button>
                  ) : (
                    <span className="key-hint">↵ to send</span>
                  )}
                  <Button
                    type="submit"
                    size="icon"
                    aria-label="Send message"
                    disabled={running || !draft.trim()}
                  >
                    <Send size={16} />
                  </Button>
                </div>
              </div>
            </form>
            <div className="composer-footnote">
              <span>Deterministic fixture · no AI inference</span>
              <span>Not persisted · resets on reload</span>
            </div>
          </div>
        </section>
        <aside className="context-panel" aria-label="Demo context">
          <div className="context-heading">
            <span>Conversation context</span>
            <span className="context-pill">Synthetic</span>
          </div>
          <div className="customer-card">
            <div className="customer-summary">
              <div className="customer-avatar">
                {item.customer
                  .split(" ")
                  .map((x) => x[0])
                  .join("")}
              </div>
              <div>
                <h2>{item.customer}</h2>
                <span className="tier">{item.tier} plan</span>
              </div>
            </div>
            <div className="customer-divider" />
            <div className="scenario-title">{item.title}</div>
            <p>{item.note}</p>
            <button className="text-button" onClick={() => setPanel("details")}>
              View session details <ArrowUpRight size={13} />
            </button>
          </div>
          <div className="context-block">
            <h3>Relevant knowledge</h3>
            {[item.source, "HELP-2"].map((id) => {
              const doc = data.sources.find((x) => x.id === id)!;
              return (
                <button
                  className="document-link"
                  key={id}
                  onClick={() => openSource(id)}
                >
                  <span className="document-icon">
                    <FileText size={17} />
                  </span>
                  <span>
                    <strong>{doc.section}</strong>
                    <small>
                      {doc.id} · version {doc.version}
                    </small>
                  </span>
                  <ArrowUpRight size={13} />
                </button>
              );
            })}
          </div>
          <div className="context-block">
            <h3>Built on evidence</h3>
            <ul className="trust-list">
              <li>
                <CircleCheck size={15} />
                Public canonical policy excerpts
              </li>
              <li>
                <ShieldCheck size={15} />
                No autonomous account actions
              </li>
              <li>
                <MicOff size={15} />
                No microphone in fixture mode
              </li>
            </ul>
          </div>
          <button
            className="reset-link"
            onClick={() => setPanel("reset")}
            disabled={running}
          >
            <RotateCcw size={14} />
            Reset this example
          </button>
        </aside>
      </div>
      {source && (
        <SourceDrawer source={source} fixture onClose={() => setSource(null)} />
      )}
      {panel === "knowledge" && (
        <Modal
          title="Public support guides"
          wide
          onClose={() => setPanel(null)}
        >
          <p className="modal-description">
            Bundled canonical excerpts. Private and restricted sources are not
            included.
          </p>
          <label className="knowledge-search">
            <Search size={17} />
            <input
              aria-label="Search public guides"
              placeholder="Search guides by title or topic"
              value={knowledgeQuery}
              onChange={(e) => setKnowledgeQuery(e.target.value)}
            />
          </label>
          <div className="knowledge-list">
            {data.sources
              .filter((x) =>
                `${x.title} ${x.section} ${x.id}`
                  .toLowerCase()
                  .includes(knowledgeQuery.toLowerCase()),
              )
              .map((x) => (
                <button
                  className="knowledge-option"
                  key={x.id + x.version}
                  onClick={() => {
                    setPanel(null);
                    setTimeout(() => openSource(x.id), 0);
                  }}
                >
                  <FileText size={18} />
                  <span>
                    <strong>{x.section}</strong>
                    <small>
                      {x.title} · v{x.version}
                    </small>
                  </span>
                  <ArrowUpRight size={15} />
                </button>
              ))}
          </div>
        </Modal>
      )}
      {panel === "scenario" && (
        <Modal
          title="Explore fixture scenarios"
          wide
          onClose={() => setPanel(null)}
        >
          <p className="modal-description">
            Six synthetic customer journeys. Selecting one replaces the local
            practice conversation; it never contacts a server.
          </p>
          <div className="scenario-list">
            {cases.map((x) => (
              <button
                className={
                  x.id === selected
                    ? "scenario-option current"
                    : "scenario-option"
                }
                key={x.id}
                onClick={() => choose(x.id)}
              >
                <span className="scenario-option-icon">
                  <MessageSquare size={18} />
                </span>
                <span>
                  <strong>{x.title}</strong>
                  <small>
                    {x.customer} · {x.tier}
                  </small>
                  <p>{x.note}</p>
                </span>
                {x.id === selected && <Check size={17} />}
              </button>
            ))}
          </div>
        </Modal>
      )}
      {panel === "outcome" && (
        <Modal title="Workflow example" onClose={() => setPanel(null)}>
          <div className="outcome-content">
            <span className="context-pill">Synthetic · read-only</span>
            <h3>{item.title}</h3>
            <p>{item.outcome}</p>
            {selected === "refund" && (
              <dl className="detail-list">
                <dt>Customer</dt>
                <dd>Mira Vale</dd>
                <dt>Invoice</dt>
                <dd>I01</dd>
                <dt>Proposed amount</dt>
                <dd>USD 29.00</dd>
                <dt>Action state</dt>
                <dd>Example only · nothing executed</dd>
              </dl>
            )}
            <p className="fine-print">
              These are authored fixture outcomes. This is not an execution
              trace, a currently valid proposal, or a new test result. Live
              confirmation and authorization remain server-owned.
            </p>
            <Button
              variant="outline"
              onClick={() => {
                setPanel(null);
                openSource(item.source);
              }}
            >
              Read applicable public source
            </Button>
          </div>
        </Modal>
      )}
      {panel === "details" && (
        <Modal title="Your fixture session" onClose={() => setPanel(null)}>
          <p className="modal-description">
            A local, synthetic practice view. No owner cookie or live session
            identity is created. Messages stay in memory and disappear on
            reload.
          </p>
          <dl className="detail-list">
            <dt>Customer</dt>
            <dd>{item.customer} · fictional</dd>
            <dt>Scenario date</dt>
            <dd>November 28, 2026</dd>
            <dt>Provider</dt>
            <dd>Deterministic bundled fixture</dd>
            <dt>Persistence</dt>
            <dd>None</dd>
            <dt>Permissions</dt>
            <dd>Public fixture sources only</dd>
          </dl>
        </Modal>
      )}
      {panel === "help" && (
        <Modal title="About SupportLoop" onClose={() => setPanel(null)}>
          <div className="help-copy">
            <h3>Support that shows its work.</h3>
            <p>
              SupportLoop is a fictional LoopDesk support assistant. This
              offline workspace uses public policy excerpts and six authored
              customer scenarios. Replies are selected deterministically; they
              are not model-generated or live retrieval results.
            </p>
            <p>
              Try a question, inspect a citation, explore a recorded
              account-workflow example or change the theme. No identity
              verification, refund, human handoff, microphone or server
              persistence runs here.
            </p>
            <p>
              The live workspace keeps the existing streaming chat, guarded
              account actions and voice path. Open it deliberately in Settings.
              The Evaluation Lab has recorded experiments, synthetic
              gap/incident review and a reversible offline candidate
              walkthrough. Agent access to real local sessions remains
              server-authorized.
            </p>
          </div>
        </Modal>
      )}
      {panel === "reset" && (
        <Modal title="Reset this example?" onClose={() => setPanel(null)}>
          <p className="modal-description">
            Restore the seeded {item.title.toLowerCase()} conversation. Local
            practice messages will be cleared.
          </p>
          <div className="modal-actions">
            <Button variant="outline" onClick={() => setPanel(null)}>
              Keep conversation
            </Button>
            <Button onClick={() => choose(selected)}>Reset example</Button>
          </div>
        </Modal>
      )}
      {simulationId && (
        <p className="simulation-reference">
          New offline simulation run · <code>{simulationId}</code> · fresh
          in-memory state
        </p>
      )}
      {inspect && (
        <Modal
          title="Fixture provenance"
          drawer
          onClose={() => {
            setInspect(false);
            inspectButton.current?.focus();
          }}
        >
          <div id="session-diagnostics" className="source-content">
            <span className="context-pill">Synthetic · no measurements</span>
            <h3>What you’re looking at</h3>
            <p>
              Actual application UI, deterministic local replies and public
              canonical excerpts. No provider request, account action or backend
              authorization was performed.
            </p>
            <dl className="detail-list">
              <dt>Mode</dt>
              <dd>Fixture</dd>
              <dt>Policy clock</dt>
              <dd>{data.fixture_date}</dd>
              <dt>Scenario</dt>
              <dd>{item.title}</dd>
              <dt>Tokens / latency</dt>
              <dd>Not measured</dd>
              <dt>Example outcome</dt>
              <dd>Authored synthetic example</dd>
            </dl>
            <p className="fine-print">
              The typing animation illustrates delivery; it is not model
              streaming or a latency benchmark. Historical benchmark results
              remain separate from this demo.
            </p>
          </div>
        </Modal>
      )}
    </AppShell>
  );
}
