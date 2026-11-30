import { useEffect, useRef, useState } from "react";
import {
  api,
  ApiError,
  parseRunEvent,
  type Run,
  type Session,
  type StartBody,
} from "./api";

type Step = {
  id: string;
  label: string;
  status: "started" | "completed" | "failed";
};
type RequestSpec = { sessionId: string; path: string; body: unknown };
type Live = { id: string; text: string; steps: Step[]; reconnecting: boolean };
const REQUEST = "supportloop.run-request.v1";

export function useChat(
  session: Session | null,
  onSession: (value: Session) => void,
  onAccepted: (text: string) => void,
) {
  const [live, setLive] = useState<Live | null>(null);
  const [running, setRunning] = useState(false);
  const [starting, setStarting] = useState(false);
  const [paused, setPaused] = useState(false);
  const [error, setError] = useState("");
  const [firstDisplayMs, setFirstDisplayMs] = useState<number | null>(null);
  const [firstDisplayRunId, setFirstDisplayRunId] = useState("");
  const refs = useRef({
    session,
    onSession,
    onAccepted,
    epoch: 0,
    controller: null as AbortController | null,
    runId: "",
    cursor: 0,
    text: "",
    steps: [] as Step[],
    spec: null as RequestSpec | null,
    locked: false,
  });
  refs.current.session = session;
  refs.current.onSession = onSession;
  refs.current.onAccepted = onAccepted;

  function detach() {
    refs.current.epoch++;
    refs.current.controller?.abort();
    refs.current.locked = false;
    setRunning(false);
    setStarting(false);
    setPaused(false);
    setLive(null);
    setError("");
  }

  async function connect(spec?: RequestSpec, resumeId?: string) {
    const ref = refs.current;
    if (ref.locked) return;
    ref.locked = true;
    const epoch = ++ref.epoch;
    const controller = new AbortController();
    ref.controller?.abort();
    ref.controller = controller;
    const current = () => ref.epoch === epoch && !controller.signal.aborted;
    const ownerSession = ref.session;
    if (!ownerSession) {
      ref.locked = false;
      return;
    }
    if (spec) {
      ref.spec = spec;
      ref.runId = "";
      ref.cursor = 0;
      ref.text = "";
      ref.steps = [];
      sessionStorage.setItem(REQUEST, JSON.stringify(spec));
      setFirstDisplayMs(null);
    } else if (resumeId && resumeId !== ref.runId) {
      ref.runId = resumeId;
      ref.cursor = 0;
      ref.text = "";
      ref.steps = [];
    }
    setError("");
    setRunning(true);
    setStarting(!ref.runId);
    setPaused(false);
    const began = performance.now();
    let displayed = false;
    let path =
      spec?.path ?? `/api/runs/${ref.runId}/events?after=${ref.cursor}`;
    let body = spec?.body;
    try {
      for (let attempt = 0; attempt < 4 && current(); attempt++) {
        let response: Response | undefined;
        try {
          response = await fetch(path, {
            method: body === undefined ? "GET" : "POST",
            credentials: "same-origin",
            headers: {
              "Content-Type": "application/json",
              "X-SupportLoop-Client": "web",
            },
            body: body === undefined ? undefined : JSON.stringify(body),
            signal: AbortSignal.any([
              controller.signal,
              AbortSignal.timeout(90000),
            ]),
          });
          if (!response.ok) {
            const problem = await response.json().catch(() => null);
            throw new ApiError(
              response.status,
              problem?.detail ?? "The stream could not be opened.",
              response.headers.has("Retry-After")
                ? Number(response.headers.get("Retry-After"))
                : null,
            );
          }
          const runId = response.headers.get("X-Run-Id");
          if (!runId || !response.body)
            throw new Error("The stream did not identify its run.");
          if (!current()) {
            await response.body.cancel();
            return;
          }
          ref.runId = runId;
          const acceptedText = (spec?.body as Partial<StartBody> | undefined)
            ?.text;
          if (acceptedText) ref.onAccepted(acceptedText);
          sessionStorage.removeItem(REQUEST);
          setLive({
            id: runId,
            text: ref.text,
            steps: ref.steps,
            reconnecting: false,
          });
          // The reservation has advanced the version. Keep reset/mode/cancel on that version.
          const reserved = await api<Session>(
            "/api/sessions/" + ownerSession.id,
          );
          if (!current()) return;
          ref.onSession(reserved);
          setStarting(false);
          let buffer = "";
          let terminal = false;
          const reader = response.body
            .pipeThrough(new TextDecoderStream())
            .getReader();
          try {
            while (current()) {
              const { value, done } = await reader.read();
              if (done) break;
              buffer = (buffer + value).replace(/\r\n/g, "\n");
              let boundary: number;
              while ((boundary = buffer.indexOf("\n\n")) >= 0) {
                const frame = buffer.slice(0, boundary);
                buffer = buffer.slice(boundary + 2);
                const data = frame
                  .split("\n")
                  .filter((l) => l.startsWith("data:"))
                  .map((l) => l.slice(5).trimStart())
                  .join("\n");
                if (!data) continue;
                const event = parseRunEvent(data, ownerSession.id, runId);
                if (event.sequence <= ref.cursor) continue;
                if (event.sequence !== ref.cursor + 1)
                  throw new Error("The replay stream skipped an event.");
                ref.cursor = event.sequence;
                if (event.type === "answer.delta") {
                  ref.text += event.payload.text;
                  if (!displayed) {
                    setFirstDisplayRunId(runId);
                    setFirstDisplayMs(Math.round(performance.now() - began));
                    displayed = true;
                  }
                } else if (event.type === "answer.completed") {
                  ref.text = event.payload.text;
                } else if (
                  event.type.startsWith("tool.") &&
                  "name" in event.payload
                ) {
                  const step: Step = {
                    id: event.payload.name + ":" + event.payload.attempt,
                    label: event.payload.detail,
                    status: event.type.slice(5) as Step["status"],
                  };
                  ref.steps = [
                    ...ref.steps.filter((s) => s.id !== step.id),
                    step,
                  ];
                } else if (
                  event.type.startsWith("step.") &&
                  "step_id" in event.payload
                ) {
                  const step: Step = {
                    id: event.payload.step_id,
                    label: event.payload.label,
                    status: event.type.slice(5) as Step["status"],
                  };
                  ref.steps = [
                    ...ref.steps.filter((s) => s.id !== step.id),
                    step,
                  ];
                } else if (
                  ["run.completed", "run.failed", "run.cancelled"].includes(
                    event.type,
                  )
                ) {
                  terminal = true;
                  if ("detail" in event.payload && event.payload.detail)
                    setError(event.payload.detail);
                }
                if (!current()) return;
                setLive({
                  id: runId,
                  text: ref.text,
                  steps: ref.steps,
                  reconnecting: false,
                });
              }
              if (terminal) break;
            }
          } finally {
            await reader.cancel().catch(() => undefined);
          }
          if (!current()) return;
          const run = await api<Run>("/api/runs/" + runId);
          if (!["pending", "running"].includes(run.status)) {
            const restored = await api<Session>(
              "/api/sessions/" + ownerSession.id,
            );
            if (!current()) return;
            ref.onSession(restored);
            setError(run.error_detail ?? "");
            setLive(null);
            setPaused(false);
            return;
          }
          throw new Error(
            "The stream disconnected while the answer was running.",
          );
        } catch (problem) {
          await response?.body?.cancel().catch(() => undefined);
          if (!current()) return;
          if (
            problem instanceof ApiError &&
            problem.status >= 400 &&
            problem.status < 500
          ) {
            sessionStorage.removeItem(REQUEST);
            throw problem;
          }
          if (attempt === 3) throw problem;
          setLive({
            id: ref.runId,
            text: ref.text,
            steps: ref.steps,
            reconnecting: true,
          });
          await new Promise<void>((resolve) => {
            const timer = setTimeout(
              resolve,
              500 * 2 ** attempt + Math.random() * 250,
            );
            controller.signal.addEventListener(
              "abort",
              () => {
                clearTimeout(timer);
                resolve();
              },
              { once: true },
            );
          });
          if (ref.runId) {
            path = `/api/runs/${ref.runId}/events?after=${ref.cursor}`;
            body = undefined;
          }
        }
      }
    } catch (problem) {
      if (current()) {
        setError(
          problem instanceof Error
            ? problem.message
            : "The answer connection was interrupted.",
        );
        setPaused(
          !(
            problem instanceof ApiError &&
            problem.status >= 400 &&
            problem.status < 500
          ),
        );
      }
    } finally {
      if (current()) {
        ref.locked = false;
        setRunning(false);
        setStarting(false);
      }
    }
  }

  useEffect(() => {
    if (!session) return;
    let saved: RequestSpec | null = null;
    try {
      saved = JSON.parse(sessionStorage.getItem(REQUEST) ?? "null");
    } catch {
      sessionStorage.removeItem(REQUEST);
    }
    if (saved?.sessionId === session.id) {
      void connect(saved);
    } else if (
      session.mode === "chat" &&
      session.last_run &&
      ["pending", "running"].includes(session.last_run.status)
    ) {
      void connect(undefined, session.last_run.id);
    }
    return () => {
      refs.current.epoch++;
      refs.current.controller?.abort();
      refs.current.locked = false;
    };
  }, [session?.id]);

  function send(text: string, failureMode?: StartBody["failure_mode"]) {
    const s = refs.current.session;
    if (!s || refs.current.locked) return;
    const body: StartBody = {
      request_id: crypto.randomUUID(),
      expected_version: s.version,
      text,
      mode: "chat",
      failure_mode: failureMode ?? null,
    };
    void connect({ sessionId: s.id, path: `/api/sessions/${s.id}/runs`, body });
  }

  function retry(supplied?: Session) {
    if (supplied) refs.current.session = supplied;
    const s = refs.current.session;
    if (!s?.last_run || refs.current.locked) return;
    void connect({
      sessionId: s.id,
      path: `/api/runs/${s.last_run.id}/retry`,
      body: { request_id: crypto.randomUUID(), expected_version: s.version },
    });
  }

  function confirm(proposal: NonNullable<Session["proposal"]>) {
    const s = refs.current.session;
    if (!s || refs.current.locked) return;
    void connect({
      sessionId: s.id,
      path: `/api/sessions/${s.id}/confirm`,
      body: {
        request_id: crypto.randomUUID(),
        expected_version: s.version,
        proposal,
      },
    });
  }

  async function stop() {
    const ref = refs.current;
    const s = ref.session;
    const id = ref.runId;
    if (!s || !id) return;
    detach();
    const epoch = ref.epoch;
    setStarting(true);
    try {
      await api<Run>(`/api/runs/${id}/cancel`, {
        request_id: crypto.randomUUID(),
        expected_version: s.version,
      });
    } catch (problem) {
      if (!(problem instanceof ApiError && problem.status === 409)) {
        setError(
          "The stop request could not be confirmed. Reload to check the saved run.",
        );
      }
    }
    try {
      const restored = await api<Session>("/api/sessions/" + s.id);
      if (ref.epoch === epoch) {
        ref.onSession(restored);
        if (
          restored.last_run &&
          ["pending", "running"].includes(restored.last_run.status)
        ) {
          ref.runId = restored.last_run.id;
          ref.cursor = 0;
          ref.text = "";
          ref.steps = [];
          setLive({
            id: ref.runId,
            text: restored.last_run.output_text,
            steps: [],
            reconnecting: false,
          });
          setPaused(true);
        }
      }
    } catch {
      setError(
        "Session storage is unavailable. Reload to check the saved run.",
      );
    } finally {
      if (ref.epoch === epoch) setStarting(false);
    }
  }

  return {
    live,
    running,
    starting,
    paused,
    error,
    firstDisplayMs,
    firstDisplayRunId,
    send,
    retry,
    confirm,
    stop,
    detach,
    reconnect: () =>
      void connect(
        refs.current.runId ? undefined : (refs.current.spec ?? undefined),
      ),
  };
}
