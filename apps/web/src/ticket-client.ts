import { useRef, useState } from "react";
import type { components } from "../../../packages/shared/api";
import { api, ApiError } from "./api";

export type Ticket = components["schemas"]["Ticket"];
export type AgentState = components["schemas"]["AgentWorkspace"];
export type TicketCommand = components["schemas"]["TicketCommand"];
export const label = (value: string) => value.replaceAll("_", " ");
export function agentUrl(id: string) {
  return `/?mode=live&workspace=agent&session=${encodeURIComponent(id)}`;
}

// Only the unresolved operation lives in memory. A retry keeps its UUID and body.
// Private drafts and internal notes never enter local/session storage.
export function useTicketWrite(onBusy?: (locked: boolean) => void) {
  const lock = useRef(false);
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState<(() => Promise<void>) | null>(null);
  const [error, setError] = useState("");
  async function write<T>(
    path: string,
    body: unknown,
    accept: (value: T) => void,
    refresh: () => Promise<void>,
    done?: () => void,
  ) {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    onBusy?.(true);
    setError("");
    const retry = () => write(path, body, accept, refresh, done);
    setPending(() => retry);
    try {
      accept(await api<T>(path, body));
      setPending(null);
      done?.();
      onBusy?.(false);
    } catch (problem) {
      setError(
        problem instanceof Error ? problem.message : "The request failed.",
      );
      if (
        problem instanceof ApiError &&
        problem.status >= 400 &&
        problem.status < 500
      ) {
        setPending(null);
        if (problem.status === 409) await refresh().catch(() => {});
        onBusy?.(false);
      }
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  return {
    write,
    busy,
    pending,
    error,
    retry: () => pending?.(),
    locked: busy || !!pending,
  };
}
