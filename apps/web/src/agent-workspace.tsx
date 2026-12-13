import { useEffect, useRef, useState } from "react";
import {
  ArrowLeft,
  ArrowUpRight,
  CheckCheck,
  FileText,
  Inbox,
  LockKeyhole,
  MessageSquare,
  Send,
  UserRound,
} from "lucide-react";
import { api, type Source } from "./api";
import { AppShell } from "./components/app-shell";
import {
  CompletionNotice,
  SavedMessages,
  useConversationScroll,
} from "./components/conversation";
import { TicketHistory } from "./components/customer-ticket";
import { Modal } from "./components/modal";
import { SourceDrawer } from "./components/source-drawer";
import { Button } from "./components/ui/button";
import {
  label,
  useTicketWrite,
  type AgentState,
  type TicketCommand,
} from "./ticket-client";

export function AgentWorkspace() {
  const id = new URLSearchParams(location.search).get("session") ?? "";
  const validId =
    /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(id);
  const [state, setState] = useState<AgentState | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [filter, setFilter] = useState("active");
  const [tab, setTab] = useState("conversation");
  const [reply, setReply] = useState("");
  const [note, setNote] = useState("");
  const [resolution, setResolution] = useState("");
  const [panel, setPanel] = useState<
    "help" | "knowledge" | "details" | "history" | "resolve" | null
  >(null);
  const [source, setSource] = useState<Source | null>(null);
  const revision = useRef(0);
  const replyField = useRef<HTMLTextAreaElement>(null);
  const takeoverButton = useRef<HTMLButtonElement>(null);
  const reopenButton = useRef<HTMLButtonElement>(null);
  const previousStatus = useRef<string | undefined>(undefined);
  const writer = useTicketWrite();
  const session = state?.session;
  const ticket = state?.tickets[0];
  const human =
    session?.control_mode === "human" && ticket?.status === "in_progress";
  const scroll = useConversationScroll(id, `${session?.messages.length}`);
  useEffect(() => {
    if (previousStatus.current && previousStatus.current !== ticket?.status) {
      if (human) replyField.current?.focus();
      else if (ticket?.status === "resolved") reopenButton.current?.focus();
      else if (ticket?.status === "assigned") takeoverButton.current?.focus();
    }
    previousStatus.current = ticket?.status;
  }, [ticket?.status, human]);
  function accept(value: AgentState) {
    revision.current++;
    setState(value);
    setLoadError("");
  }
  async function refresh() {
    if (!validId) {
      setLoadError("Open the agent sandbox from a customer session first.");
      setLoading(false);
      return;
    }
    const before = revision.current;
    try {
      const value = await api<AgentState>(`/api/agent/sessions/${id}`);
      if (before === revision.current) accept(value);
    } catch (e) {
      setLoadError(
        e instanceof Error ? e.message : "The sandbox is unavailable.",
      );
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => {
    void refresh();
  }, []);
  useEffect(() => {
    if (writer.locked || !validId) return;
    let current = true;
    const timer = setInterval(() => {
      if (document.visibilityState !== "visible") return;
      const before = revision.current;
      void api<AgentState>(`/api/agent/sessions/${id}`)
        .then((value) => {
          if (current && before === revision.current) accept(value);
        })
        .catch((e) => {
          if (current) setLoadError(e.message);
        });
    }, 5000);
    return () => {
      current = false;
      clearInterval(timer);
    };
  }, [id, writer.locked]);
  function customer() {
    if (validId) localStorage.setItem("supportloop.session.v1", id);
    location.assign("/?mode=live");
  }
  function command(
    action: TicketCommand["action"],
    fields: Partial<TicketCommand> = {},
    done?: () => void,
  ) {
    if (!session || !ticket || writer.locked) return;
    void writer.write<AgentState>(
      `/api/agent/sessions/${id}/tickets/${ticket.id}/commands`,
      {
        request_id: crypto.randomUUID(),
        expected_version: session.version,
        expected_ticket_version: ticket.version,
        action,
        ...fields,
      },
      accept,
      refresh,
      done,
    );
  }
  async function openSource(sourceId: string, version?: number) {
    try {
      setSource(
        await api<Source>(
          `/api/sources/${sourceId}?session_id=${id}${version ? `&version=${version}` : ""}`,
        ),
      );
    } catch (e) {
      setLoadError(e instanceof Error ? e.message : "Source unavailable.");
    }
  }
  const matched =
    ticket &&
    (filter === "all" ||
      (filter === "resolved"
        ? ticket.status === "resolved"
        : ticket.status !== "resolved"));
  return (
    <AppShell
      provenance="live"
      workspace="agent"
      title="Inbox"
      history={[]}
      currentId={id}
      locked={writer.locked}
      onOpen={customer}
      onNew={customer}
      onCustomer={customer}
      onTraces={() =>
        location.assign(`/?mode=live&workspace=traces&session=${id}`)
      }
      onKnowledge={() => setPanel("knowledge")}
      onDetails={() => setPanel("details")}
      onHelp={() => setPanel("help")}
      onInspect={() => setPanel("history")}
    >
      <div className="conversation-header agent-heading">
        <div>
          <div className="eyebrow">AGENT WORKSPACE</div>
          <h1>A thoughtful handoff.</h1>
          <p>One conversation. Clear ownership. Every change recorded.</p>
        </div>
        <Button variant="outline" disabled={writer.locked} onClick={customer}>
          <ArrowUpRight size={16} /> Customer view
        </Button>
      </div>
      <div className="demo-banner">
        <span className="foundation-label">Simulated human support</span>
        <p>
          This sandbox contains only the current session’s case. No real agent
          is contacted; no model is called by agent controls.
        </p>
      </div>
      <div className="agent-mobile-tabs" role="group" aria-label="Inbox panels">
        {["queue", "conversation", "context"].map((value) => (
          <button
            key={value}
            aria-pressed={tab === value}
            onClick={() => setTab(value)}
          >
            {label(value)}
          </button>
        ))}
      </div>
      {(loadError || writer.error || (writer.pending && !writer.busy)) && (
        <div className="agent-alert" role="alert">
          <p>
            {writer.error || loadError || "A request is awaiting confirmation."}
          </p>
          {writer.pending ? (
            <Button
              variant="outline"
              size="small"
              disabled={writer.busy}
              onClick={() => void writer.retry()}
            >
              Retry same operation
            </Button>
          ) : (
            <Button
              variant="outline"
              size="small"
              onClick={() => void refresh()}
            >
              Reload sandbox
            </Button>
          )}
        </div>
      )}
      <div className="agent-grid" data-panel={tab}>
        <aside className="agent-queue" aria-label="Case queue">
          <div className="agent-section-heading">
            <h2>
              <Inbox size={17} /> Inbox
            </h2>
            <span>{state?.tickets.length ?? "—"}</span>
          </div>
          <label className="agent-filter" htmlFor="case-filter">
            Show cases
            <select
              id="case-filter"
              aria-label="Show cases"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            >
              <option value="active">Active</option>
              <option value="resolved">Resolved</option>
              <option value="all">All cases</option>
            </select>
          </label>
          {matched ? (
            <button
              className="case-item selected"
              onClick={() => setTab("conversation")}
            >
              <div>
                <span className="ticket-status" data-status={ticket.status}>
                  {label(ticket.status)}
                </span>
                <span className="case-reference">#{ticket.id.slice(0, 8)}</span>
              </div>
              <strong>{session?.scenario.name}</strong>
              <p>{ticket.handoff.issue}</p>
              <small>
                {ticket.priority} priority · {label(ticket.reason)}
              </small>
              <time dateTime={ticket.updated_at}>
                Updated{" "}
                {new Date(ticket.updated_at).toLocaleTimeString([], {
                  hour: "numeric",
                  minute: "2-digit",
                })}
              </time>
            </button>
          ) : (
            <div className="agent-empty">
              <Inbox size={26} />
              <h3>{loading ? "Loading your sandbox…" : "No matching cases"}</h3>
              <p>
                {ticket
                  ? "Choose another filter to see this session’s case."
                  : "Request a handoff in Customer view, or use the existing policy and account workflows to create one."}
              </p>
              {!ticket && (
                <Button variant="outline" onClick={customer}>
                  Return to customer
                </Button>
              )}
            </div>
          )}
          <p className="queue-scope">
            <LockKeyhole size={13} /> Isolated session · one current case
            <br />
            Expires with the customer session.
          </p>
        </aside>
        <section
          className="conversation agent-conversation"
          aria-label="Agent conversation"
        >
          <div className="conversation-toolbar">
            <div>
              <strong>{session?.scenario.name ?? "Private sandbox"}</strong>
              <span className="agent-owner">
                <UserRound size={13} />{" "}
                {human ? "Demo agent owns replies" : "AI owns replies"}
              </span>
            </div>
            <Button
              size="small"
              variant="ghost"
              disabled={!ticket}
              onClick={() => setPanel("history")}
            >
              Case history
            </Button>
          </div>
          {ticket && (
            <div className="handoff-strip">
              <span className="ticket-status" data-status={ticket.status}>
                {label(ticket.status)}
              </span>
              <p>
                {human
                  ? "AI is paused. Only your approved replies are sent."
                  : ticket.status === "resolved"
                    ? "Resolution recorded. The customer can provide feedback or reopen."
                    : "Take over to send a simulated human reply."}
              </p>
            </div>
          )}
          <div
            className="message-list"
            ref={scroll.ref}
            onScroll={scroll.onScroll}
          >
            {session && (
              <SavedMessages
                messages={session.messages}
                onSource={(sourceId, version) =>
                  void openSource(sourceId, version)
                }
                customerLabel={session.scenario.name}
              />
            )}
            {!session?.messages.length && (
              <div className="agent-empty">
                <MessageSquare size={28} />
                <h3>
                  {loading
                    ? "Opening conversation…"
                    : "The conversation starts here"}
                </h3>
                <p>
                  {ticket?.handoff.issue ??
                    "Messages appear after the customer starts a conversation."}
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
          <div className="agent-compose">
            <div className="ticket-actions">
              {ticket &&
                ["queued", "assigned", "reopened"].includes(ticket.status) && (
                  <>
                    {ticket.assignee !== "demo_agent" && (
                      <Button
                        variant="outline"
                        size="small"
                        disabled={writer.locked}
                        onClick={() => command("assign")}
                      >
                        Assign to me
                      </Button>
                    )}
                    <Button
                      size="small"
                      disabled={writer.locked}
                      ref={takeoverButton}
                      onClick={() => command("takeover")}
                    >
                      Take over conversation
                    </Button>
                  </>
                )}
              {human && (
                <>
                  <Button
                    variant="outline"
                    size="small"
                    disabled={writer.locked}
                    onClick={() => command("return_ai")}
                  >
                    Return to AI
                  </Button>
                  <Button
                    variant="outline"
                    size="small"
                    disabled={writer.locked}
                    onClick={() => setPanel("resolve")}
                  >
                    <CheckCheck size={14} /> Resolve case
                  </Button>
                </>
              )}
              {ticket?.status === "resolved" && (
                <Button
                  variant="outline"
                  size="small"
                  disabled={writer.locked}
                  ref={reopenButton}
                  onClick={() => command("reopen")}
                >
                  Reopen case
                </Button>
              )}
            </div>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (human && reply.trim())
                  command("reply", { text: reply.trim() }, () => setReply(""));
              }}
            >
              <label htmlFor="agent-reply">
                Reply as Demo agent{" "}
                <span>Simulated human · visible to customer</span>
              </label>
              <textarea
                id="agent-reply"
                ref={replyField}
                maxLength={4000}
                rows={3}
                value={reply}
                onChange={(e) => setReply(e.target.value)}
                disabled={!human || writer.locked}
                placeholder={
                  human
                    ? "Write a careful, evidence-based reply…"
                    : "Take over the conversation to reply."
                }
              />
              <div className="agent-compose-bottom">
                <button
                  type="button"
                  className="text-button"
                  disabled={!human || writer.locked || !!reply}
                  onClick={() =>
                    setReply(
                      "Thanks for sharing this. I’m reviewing the available evidence and what remains unresolved. Which part of the issue would you like me to clarify first?",
                    )
                  }
                >
                  Insert editable suggestion
                </button>
                <Button
                  type="submit"
                  disabled={!human || writer.locked || !reply.trim()}
                >
                  <Send size={14} /> Approve & send
                </Button>
              </div>
              <p className="fine-print">
                Suggestions are fixed writing templates, not generated answers.
                Review facts and sources before sending. Account actions still
                require the original exact confirmation flow.
              </p>
            </form>
          </div>
        </section>
        <aside className="agent-context" aria-label="Agent case context">
          <div className="agent-section-heading">
            <h2>Case context</h2>
            <LockKeyhole size={15} />
          </div>
          {session && (
            <div className="agent-context-block">
              <div className="customer-avatar">
                {session.scenario.name
                  .split(" ")
                  .map((x) => x[0])
                  .join("")}
              </div>
              <h3>{session.scenario.name}</h3>
              <p>
                {session.scenario.tier} ·{" "}
                {session.verified
                  ? "Verified fictional account"
                  : "Account not verified"}
              </p>
              <p>{session.scenario.description}</p>
            </div>
          )}
          {ticket && (
            <>
              <div className="agent-context-block">
                <label className="agent-filter" htmlFor="case-priority">
                  Priority
                  <select
                    id="case-priority"
                    aria-label="Priority"
                    value={ticket.priority}
                    disabled={writer.locked}
                    onChange={(e) =>
                      command("priority", {
                        priority: e.target.value as TicketCommand["priority"],
                      })
                    }
                  >
                    <option value="low">Low</option>
                    <option value="normal">Normal</option>
                    <option value="high">High</option>
                  </select>
                </label>
                <h3>Structured handoff</h3>
                <dl className="handoff-details">
                  <dt>Reason</dt>
                  <dd>{label(ticket.reason)}</dd>
                  <dt>Issue</dt>
                  <dd>{ticket.handoff.issue}</dd>
                  <dt>Attempted steps</dt>
                  <dd>
                    {ticket.handoff.attempted_steps.join(", ") ||
                      "No tool steps recorded"}
                  </dd>
                  <dt>Unresolved</dt>
                  <dd>{ticket.handoff.unresolved_questions.join(" ")}</dd>
                </dl>
                <h3>Evidence</h3>
                {ticket.handoff.evidence_ids.length ? (
                  ticket.handoff.evidence_ids.map((sourceId) => (
                    <button
                      className="agent-source"
                      key={sourceId}
                      onClick={() => void openSource(sourceId)}
                    >
                      <FileText size={15} />
                      {sourceId}
                      <ArrowUpRight size={13} />
                    </button>
                  ))
                ) : (
                  <p className="fine-print">
                    No verified policy evidence was attached to this handoff.
                  </p>
                )}
              </div>
              <div className="agent-context-block internal-notes">
                <h3>
                  <LockKeyhole size={14} /> Internal notes
                </h3>
                <p className="fine-print">
                  Agent only. Never sent to the customer or the model.
                </p>
                {(ticket.internal_notes ?? []).map((item) => (
                  <article className="internal-note" key={item.id}>
                    <p>{item.text}</p>
                    <time dateTime={item.created_at}>
                      {new Date(item.created_at).toLocaleString()}
                    </time>
                  </article>
                ))}
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    if (note.trim())
                      command("note", { text: note.trim() }, () => setNote(""));
                  }}
                >
                  <label className="sr-only" htmlFor="internal-note">
                    Private internal note
                  </label>
                  <textarea
                    id="internal-note"
                    rows={3}
                    maxLength={2000}
                    value={note}
                    onChange={(e) => setNote(e.target.value)}
                    disabled={writer.locked}
                    placeholder="Add a private note…"
                  />
                  <Button
                    variant="outline"
                    size="small"
                    type="submit"
                    disabled={writer.locked || !note.trim()}
                  >
                    Save internal note
                  </Button>
                </form>
              </div>
              {ticket.resolution && (
                <div className="agent-context-block">
                  <h3>Resolution</h3>
                  <p>{ticket.resolution}</p>
                  <p className="fine-print">
                    Feedback: {ticket.feedback ?? "Not provided"}
                  </p>
                </div>
              )}
            </>
          )}
        </aside>
      </div>
      {panel && (
        <Modal
          title={
            panel === "resolve"
              ? "Record a resolution"
              : panel === "history"
                ? "Case history"
                : panel === "knowledge"
                  ? "Available policy sources"
                  : panel === "details"
                    ? "Sandbox details"
                    : "About the agent sandbox"
          }
          onClose={() => setPanel(null)}
        >
          {panel === "history" ? (
            ticket ? (
              <TicketHistory ticket={ticket} />
            ) : (
              <p className="modal-description">
                No case exists in this session yet.
              </p>
            )
          ) : panel === "resolve" ? (
            <form
              className="ticket-form"
              onSubmit={(e) => {
                e.preventDefault();
                if (resolution.trim())
                  command("resolve", { text: resolution.trim() }, () => {
                    setResolution("");
                    setPanel(null);
                  });
              }}
            >
              <p className="modal-description">
                Record what was resolved and any remaining limits. This sends no
                message and executes no account action.
              </p>
              <label htmlFor="resolution">Resolution outcome</label>
              <textarea
                autoFocus
                id="resolution"
                rows={4}
                maxLength={500}
                required
                value={resolution}
                disabled={writer.locked}
                onChange={(e) => setResolution(e.target.value)}
              />
              <Button
                disabled={writer.locked || !resolution.trim()}
                type="submit"
              >
                Record resolution
              </Button>
              {writer.error && <p role="alert">{writer.error}</p>}
              {writer.pending && !writer.busy && (
                <Button type="button" onClick={() => void writer.retry()}>
                  Retry same operation
                </Button>
              )}
            </form>
          ) : panel === "knowledge" ? (
            <>
              <p className="modal-description">
                The existing source endpoint enforces this customer’s verified
                permissions. Agent role adds no policy access.
              </p>
              {["BILL-1", "GUIDE-1"].map((sourceId) => (
                <button
                  key={sourceId}
                  className="knowledge-option"
                  onClick={() => void openSource(sourceId)}
                >
                  <FileText size={20} />
                  {sourceId}
                </button>
              ))}
            </>
          ) : (
            <>
              <p className="modal-description">
                A fictional agent role issued by the server, bound to your owner
                cookie, current session and generation. One active case per
                session generation keeps this demo small and isolated.
              </p>
              <p className="fine-print">
                {session
                  ? `Session ${session.id} · expires ${new Date(session.expires_at).toLocaleString()}.`
                  : "No authorized session loaded."}{" "}
                Session cleanup also removes tickets, notes and agent access.
                Switching views does not grant access. Internal drafts stay in
                memory and are discarded on navigation.
              </p>
              <Button
                variant="outline"
                disabled={writer.locked}
                onClick={customer}
              >
                <ArrowLeft size={15} /> Return to customer
              </Button>
            </>
          )}
        </Modal>
      )}
      {source && (
        <SourceDrawer source={source} onClose={() => setSource(null)} />
      )}
    </AppShell>
  );
}
