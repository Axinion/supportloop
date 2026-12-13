import { useEffect, useRef, useState } from "react";
import { ArrowUpRight, LifeBuoy, CheckCheck } from "lucide-react";
import { api, type Session } from "../api";
import { agentUrl, label, useTicketWrite, type Ticket } from "../ticket-client";
import { Modal } from "./modal";
import { Button } from "./ui/button";

export function TicketHistory({ ticket }: { ticket: Ticket }) {
  return (
    <ol className="ticket-timeline">
      {(ticket.history ?? []).map((event) => (
        <li key={event.sequence}>
          <span className="timeline-dot" />
          <div>
            <p>{event.detail}</p>
            <time dateTime={event.created_at}>
              {new Date(event.created_at).toLocaleString()}
            </time>
          </div>
        </li>
      ))}
    </ol>
  );
}

export function CustomerTicket({
  session,
  disabled,
  onSession,
  onBusy,
  openAgent,
  onAgentOpened,
}: {
  session: Session;
  disabled: boolean;
  onSession: (s: Session) => void;
  onBusy: (b: boolean) => void;
  openAgent?: boolean;
  onAgentOpened?: () => void;
}) {
  const trackButton = useRef<HTMLButtonElement>(null);
  const created = useRef(false);
  const [panel, setPanel] = useState<"request" | "track" | "agent" | null>(
    null,
  );
  useEffect(() => {
    if (openAgent) {
      setPanel("agent");
      onAgentOpened?.();
    }
  }, [openAgent]);
  const [issue, setIssue] = useState("");
  const writer = useTicketWrite(onBusy);
  const ticket = session.ticket;
  const locked = disabled || writer.locked;
  useEffect(() => {
    if (created.current && ticket && panel === null) {
      created.current = false;
      trackButton.current?.focus();
    }
  }, [ticket?.id, panel]);
  const refresh = async () =>
    onSession(await api<Session>(`/api/sessions/${session.id}`));
  function command(
    action: "reopen" | "feedback",
    feedback?: "helpful" | "unhelpful",
  ) {
    if (!ticket || locked) return;
    void writer.write<Session>(
      `/api/sessions/${session.id}/ticket/commands`,
      {
        request_id: crypto.randomUUID(),
        expected_version: session.version,
        expected_ticket_version: ticket.version,
        action,
        ...(feedback ? { feedback } : {}),
      },
      onSession,
      refresh,
    );
  }
  return (
    <section
      className="context-block ticket-summary"
      aria-label="Your support case"
    >
      <h3>
        <LifeBuoy size={16} /> Human handoff
      </h3>
      {ticket ? (
        <>
          <div className="ticket-status" data-status={ticket.status}>
            {label(ticket.status)}
          </div>
          <p>
            {session.control_mode === "human"
              ? "The simulated agent has taken over. New messages go to the agent; AI replies are paused."
              : ticket.status === "resolved"
                ? "Your simulated case has a recorded resolution."
                : "Your case is saved. AI retains reply control until the simulated agent takes over."}
          </p>
          <Button
            variant="outline"
            size="small"
            ref={trackButton}
            onClick={() => setPanel("track")}
          >
            Track case
          </Button>
        </>
      ) : (
        <>
          <p>
            Need another perspective? Create a private case for the fictional
            demo agent.
          </p>
          <Button
            variant="outline"
            size="small"
            disabled={locked}
            onClick={() => setPanel("request")}
          >
            Request human handoff
          </Button>
        </>
      )}
      <button
        className="agent-entry"
        disabled={locked}
        onClick={() => setPanel("agent")}
      >
        Open agent sandbox <ArrowUpRight size={14} />
      </button>
      {writer.error && (
        <p role="alert" className="ticket-error">
          {writer.error}
        </p>
      )}
      {writer.pending && !writer.busy && (
        <Button
          size="small"
          variant="outline"
          onClick={() => void writer.retry()}
        >
          Retry same operation
        </Button>
      )}
      {panel === "request" && (
        <Modal
          title="Request a simulated handoff"
          onClose={() => setPanel(null)}
        >
          <p className="modal-description">
            This saves a case in your isolated demo session. No real support
            team is contacted.
          </p>
          <div className="handoff-examples">
            <button
              type="button"
              onClick={() =>
                setIssue(
                  "Please review my disputed fictional refund. The cancellation record and invoice appear to disagree.",
                )
              }
            >
              Disputed refund
            </button>
            <button
              type="button"
              onClick={() =>
                setIssue(
                  "I cannot find approved documentation for this feature. Please clarify what remains unsupported.",
                )
              }
            >
              Unknown documentation
            </button>
          </div>
          <form
            className="ticket-form"
            onSubmit={(e) => {
              e.preventDefault();
              if (locked || !issue.trim()) return;
              void writer.write<Session>(
                `/api/sessions/${session.id}/handoff`,
                {
                  request_id: crypto.randomUUID(),
                  expected_version: session.version,
                  issue: issue.trim(),
                },
                onSession,
                refresh,
                () => {
                  created.current = true;
                  setIssue("");
                  setPanel(null);
                },
              );
            }}
          >
            <label htmlFor="handoff-issue">What still needs attention?</label>
            <textarea
              id="handoff-issue"
              autoFocus
              maxLength={500}
              required
              rows={4}
              value={issue}
              onChange={(e) => setIssue(e.target.value)}
              disabled={locked}
              placeholder="Use fictional details only."
            />
            <Button type="submit" disabled={locked || !issue.trim()}>
              Create support case
            </Button>
            {writer.error && <p role="alert">{writer.error}</p>}
            {writer.pending && !writer.busy && (
              <Button
                type="button"
                variant="outline"
                onClick={() => void writer.retry()}
              >
                Retry same operation
              </Button>
            )}
          </form>
        </Modal>
      )}
      {panel === "agent" && (
        <Modal title="Enter the agent sandbox" onClose={() => setPanel(null)}>
          <p className="modal-description">
            Act as the fictional demo agent for this session only. You can read
            internal notes and send replies clearly labeled as simulated human
            support. Other visitors’ cases stay inaccessible.
          </p>
          <p className="fine-print">
            This grants an expiring server-issued role for your current session.
            It is a demonstration, not staff authentication.
          </p>
          {writer.error && <p role="alert">{writer.error}</p>}
          {writer.pending && !writer.busy && (
            <Button variant="outline" onClick={() => void writer.retry()}>
              Retry same operation
            </Button>
          )}
          <div className="modal-actions">
            <Button variant="outline" onClick={() => setPanel(null)}>
              Stay as customer
            </Button>
            <Button
              disabled={locked}
              onClick={() =>
                void writer.write(
                  `/api/sessions/${session.id}/agent-access`,
                  {
                    request_id: crypto.randomUUID(),
                    expected_version: session.version,
                    accept_simulated_role: true,
                  },
                  () => location.assign(agentUrl(session.id)),
                  refresh,
                )
              }
            >
              Enter simulated agent role
            </Button>
          </div>
        </Modal>
      )}
      {panel === "track" && ticket && (
        <Modal title="Your support case" onClose={() => setPanel(null)}>
          <div className="ticket-modal-meta">
            <span className="ticket-status" data-status={ticket.status}>
              {label(ticket.status)}
            </span>
            <span>
              {label(ticket.reason)} · {ticket.priority} priority
            </span>
          </div>
          <p className="modal-description">{ticket.handoff.issue}</p>
          <p className="fine-print">
            Case {ticket.id.slice(0, 8)} · Created{" "}
            {new Date(ticket.created_at).toLocaleString()} · Simulated human
            support
          </p>
          {ticket.resolution && (
            <div className="resolution-card">
              <CheckCheck size={18} />
              <p>{ticket.resolution}</p>
            </div>
          )}
          <TicketHistory ticket={ticket} />
          {ticket.status === "resolved" && (
            <>
              <p className="fine-print">
                Was this resolution helpful?{" "}
                {ticket.feedback ? `Recorded: ${ticket.feedback}.` : ""}
              </p>
              <div className="ticket-actions">
                <Button
                  variant="outline"
                  disabled={locked}
                  onClick={() => command("feedback", "helpful")}
                >
                  Helpful
                </Button>
                <Button
                  variant="outline"
                  disabled={locked}
                  onClick={() => command("feedback", "unhelpful")}
                >
                  Not helpful
                </Button>
                <Button disabled={locked} onClick={() => command("reopen")}>
                  Reopen case
                </Button>
              </div>
            </>
          )}
          {writer.error && <p role="alert">{writer.error}</p>}
        </Modal>
      )}
    </section>
  );
}
