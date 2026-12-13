import { CheckCheck, Headphones, UserRound } from "lucide-react";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { Session } from "../api";
import { Button } from "./ui/button";

export function useConversationScroll(
  identity: string | undefined,
  revision: string,
) {
  const ref = useRef<HTMLDivElement>(null);
  const pinned = useRef(true);
  const [away, setAway] = useState(false);
  useLayoutEffect(() => {
    pinned.current = true;
    setAway(false);
  }, [identity]);
  useLayoutEffect(() => {
    if (pinned.current && ref.current)
      ref.current.scrollTop = ref.current.scrollHeight;
  }, [identity, revision]);
  function onScroll() {
    const el = ref.current;
    if (!el) return;
    pinned.current = el.scrollHeight - el.scrollTop - el.clientHeight < 64;
    setAway(!pinned.current);
  }
  function latest() {
    pinned.current = true;
    setAway(false);
    if (ref.current) ref.current.scrollTop = ref.current.scrollHeight;
  }
  return { ref, onScroll, away, latest };
}

export function CompletionNotice({
  messages,
}: {
  messages: Session["messages"];
}) {
  const previous = useRef(messages.at(-1)?.id);
  const [notice, setNotice] = useState("");
  useEffect(() => {
    const last = messages.at(-1);
    if (last?.id !== previous.current && last?.role === "assistant") {
      setNotice(
        last.status === "interrupted"
          ? "Response stopped. Partial answer saved."
          : `${last.author_kind === "human" ? "Simulated demo agent reply saved" : "SupportLoop response complete"}. Conversation has ${messages.length} messages. Read the latest answer and sources.`,
      );
    } else if (last?.role === "user") setNotice("");
    previous.current = last?.id;
  }, [messages]);
  return (
    <p className="sr-only" role="status" aria-atomic="true">
      {notice}
    </p>
  );
}

export function SavedMessages({
  messages,
  onSource,
  fixture = false,
  customerLabel = "You",
}: {
  messages: Session["messages"];
  onSource: (id: string, version?: number) => void;
  fixture?: boolean;
  customerLabel?: string;
}) {
  return (
    <>
      {messages.map((message, index) => {
        const human = message.author_kind === "human";
        const grouped =
          messages[index - 1]?.role === message.role &&
          messages[index - 1]?.author_kind === message.author_kind;
        return (
          <article
            className={`message-row ${message.role === "assistant" ? "assistant-row" : "user-row"}${grouped ? " grouped" : ""}`}
            key={message.id}
          >
            <div
              className={
                message.role === "assistant"
                  ? "message-avatar assistant-avatar"
                  : "message-avatar"
              }
              aria-hidden="true"
            >
              {human ? (
                <UserRound size={16} />
              ) : message.role === "assistant" ? (
                <Headphones size={16} />
              ) : (
                customerLabel[0]
              )}
            </div>
            <div className="message-body">
              {!grouped && (
                <div className="message-meta">
                  <strong>
                    {human
                      ? "Demo agent"
                      : message.role === "assistant"
                        ? "SupportLoop"
                        : customerLabel}
                  </strong>
                  <time dateTime={message.created_at}>
                    {new Date(message.created_at).toLocaleTimeString([], {
                      hour: "numeric",
                      minute: "2-digit",
                    })}
                  </time>
                  {message.role === "assistant" && !human && !fixture && (
                    <span className="message-origin">AI assistant</span>
                  )}
                  {human && (
                    <span className="message-origin human-origin">
                      Simulated human
                    </span>
                  )}
                  {fixture && <span className="message-origin">Fixture</span>}
                </div>
              )}
              <p>{message.text}</p>
              {!!message.citations?.length && (
                <div className="citation-list">
                  {(message.citations ?? []).map((citation) => (
                    <Button
                      key={`${citation.id}:${citation.version}:${citation.section}`}
                      variant="outline"
                      size="small"
                      onClick={() => onSource(citation.id, citation.version)}
                    >
                      <span className="citation-index">↗</span>
                      <span>
                        {citation.section}
                        <small>
                          {citation.id} · v{citation.version}
                        </small>
                      </span>
                    </Button>
                  ))}
                </div>
              )}
              {message.status === "interrupted" && (
                <div className="message-receipt">
                  <CheckCheck size={13} />
                  Interrupted · partial answer saved
                </div>
              )}
            </div>
          </article>
        );
      })}
    </>
  );
}
