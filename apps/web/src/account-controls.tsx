import { useEffect, useState } from "react";
import { api, type Session } from "./api";
import type { components } from "../../../packages/shared/api";
import { Button } from "./components/ui/button";

type Card = components["schemas"]["ChallengeCard"];
export function AccountControls({
  session,
  disabled,
  onSession,
  onRetry,
  onConfirm,
}: {
  session: Session;
  disabled: boolean;
  onSession: (s: Session) => void;
  onRetry: (s?: Session) => void;
  onConfirm: (p: NonNullable<Session["proposal"]>) => void;
}) {
  const [card, setCard] = useState<Card | null>(null);
  const [code, setCode] = useState("");
  const [working, setWorking] = useState(false);
  const [note, setNote] = useState("");
  useEffect(() => {
    setCard(null);
    setCode("");
    setNote("");
  }, [session.id, session.generation]);
  const mutate = async (kind: string, extra: object = {}) => {
    setWorking(true);
    setNote("");
    try {
      const result = await api<Session | Card>(
        `/api/sessions/${session.id}/${kind}`,
        {
          request_id: crypto.randomUUID(),
          expected_version: session.version,
          ...extra,
        },
      );
      if (kind === "challenge") {
        const next = result as Card;
        setCard(next);
        onSession(next.session);
      } else {
        const next = result as Session;
        onSession(next);
        if (kind === "verify") {
          setCode("");
          setCard(null);
          setNote(
            next.verified
              ? "Demo identity verified."
              : "The fictional code did not match. Private account access remains blocked.",
          );
        }
        if (kind === "reference") onRetry(next);
      }
    } catch (error) {
      setNote(
        error instanceof Error ? error.message : "Please reload and retry.",
      );
    } finally {
      setWorking(false);
    }
  };
  const reason = session.last_run?.finish_reason;
  const locked = disabled || working;
  return (
    <section className="account-controls" aria-label="Demo account workflow">
      <strong>
        {session.verified
          ? "Demo identity verified"
          : "Fictional account verification"}
      </strong>
      <p>Fictional codes and simulated actions only. No real money moves.</p>
      {!session.verified && (
        <Button
          variant="outline"
          size="small"
          disabled={locked}
          onClick={() => void mutate("challenge")}
        >
          Open demo verification card
        </Button>
      )}
      {card && !session.verified && (
        <div className="verification-card">
          <p>
            One-use fictional code for {session.scenario.name}:{" "}
            <code>{card.code}</code>
          </p>
          <label htmlFor="demo-code">Enter demo code</label>
          <input
            id="demo-code"
            autoComplete="off"
            value={code}
            maxLength={32}
            onChange={(e) => setCode(e.target.value)}
            disabled={locked}
          />
          <Button
            size="small"
            disabled={locked || !code.trim()}
            onClick={() =>
              void mutate("verify", { challenge_id: card.id, code })
            }
          >
            Verify demo identity
          </Button>
        </div>
      )}
      {note && <p role="status">{note}</p>}
      {session.verified && reason === "VERIFY_REQUIRED" && (
        <Button size="small" disabled={locked} onClick={() => onRetry()}>
          Continue account check
        </Button>
      )}
      {session.verified && reason === "NEEDS_REFERENCE" && (
        <Button
          size="small"
          variant="outline"
          disabled={locked}
          onClick={() => void mutate("reference", { unresolved: true })}
        >
          Reference unresolved · request simulated review
        </Button>
      )}
      {session.proposal && (
        <div className="refund-proposal">
          <strong>Confirm this exact simulated refund</strong>
          <dl>
            <dt>Customer</dt>
            <dd>{session.proposal.customer}</dd>
            <dt>Invoice</dt>
            <dd>{session.proposal.invoice}</dd>
            <dt>Amount</dt>
            <dd>
              {session.proposal.currency}{" "}
              {(session.proposal.amount_cents / 100).toFixed(2)}
            </dd>
            <dt>Proposal</dt>
            <dd>
              Version {session.proposal.version} · expires{" "}
              {new Date(session.proposal.expires_at).toLocaleTimeString()}
            </dd>
          </dl>
          <Button
            disabled={locked}
            onClick={() => onConfirm(session.proposal!)}
          >
            Confirm simulated refund
          </Button>
        </div>
      )}
      {(session.actions ?? []).map((action, index) => (
        <div className="action-receipt" key={index}>
          <strong>Simulated {String(action.kind)} recorded</strong>
          <p>
            {String(action.id)} · Invoice {String(action.invoice)}
          </p>
        </div>
      ))}
    </section>
  );
}
