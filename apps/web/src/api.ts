import type { components } from "../../../packages/shared/api";

export type Session = components["schemas"]["Session"];
export type Scenario = components["schemas"]["Scenario"];
export type Trace = components["schemas"]["Trace"];
export type Mode = Session["mode"];
export type SaveBody = components["schemas"]["SaveMessage"];
export type ResetBody = components["schemas"]["ResetSession"];
export type ModeBody = components["schemas"]["SetMode"];
export type Pending =
  | { sessionId: string; kind: "messages"; body: SaveBody }
  | { sessionId: string; kind: "reset"; body: ResetBody }
  | { sessionId: string; kind: "mode"; body: ModeBody };

export type Source = {
  title: string;
  effective_from: string;
  effective_to: string | null;
  id: string;
  version: number;
  section: string;
  text: string;
  tier: string;
};

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public retryAfter: number | null = null,
  ) {
    super(message);
  }
}

export async function api<T>(path: string, body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, {
      method: body === undefined ? "GET" : "POST",
      credentials: "same-origin",
      headers: {
        "Content-Type": "application/json",
        "X-SupportLoop-Client": "web",
      },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: AbortSignal.timeout(20000),
    });
  } catch {
    throw new ApiError(
      0,
      "We couldn’t reach the server. It may be waking up. Wait a minute, then reload to restore your saved session.",
    );
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(
      response.status,
      typeof data?.detail === "string"
        ? data.detail
        : "This request could not be completed.",
      response.headers.has("Retry-After")
        ? Number(response.headers.get("Retry-After"))
        : null,
    );
  }
  if (data === null) {
    throw new ApiError(
      503,
      "The server is starting or unavailable. Wait a minute, then reload to restore your saved session.",
    );
  }
  return data as T;
}

export type Run = components["schemas"]["RunView"];
export type RunEvent = components["schemas"]["RunEvent"];
export type StartBody = components["schemas"]["StartRun"];
export type Capabilities = components["schemas"]["Capabilities"];

export function parseRunEvent(
  data: string,
  sessionId: string,
  runId: string,
): RunEvent {
  const value = JSON.parse(data) as RunEvent;
  if (
    !value ||
    value.schemaVersion !== 1 ||
    value.sessionId !== sessionId ||
    value.runId !== runId ||
    !Number.isInteger(value.sequence) ||
    value.sequence < 1 ||
    typeof value.turnId !== "string" ||
    !Number.isFinite(Date.parse(value.timestamp)) ||
    !value.payload ||
    typeof value.payload !== "object"
  ) {
    throw new Error("The event stream returned an invalid envelope.");
  }
  switch (value.type) {
    case "answer.delta":
    case "answer.completed":
      if (
        typeof value.payload.text !== "string" ||
        !Array.isArray(value.payload.source_ids)
      ) {
        throw new Error("The event stream returned invalid answer data.");
      }
      break;
    case "step.started":
    case "step.completed":
    case "step.failed":
      if (
        typeof value.payload.step_id !== "string" ||
        typeof value.payload.label !== "string"
      ) {
        throw new Error("The event stream returned invalid step data.");
      }
      break;
    case "tool.started":
    case "tool.completed":
    case "tool.failed":
      if (
        typeof value.payload.name !== "string" ||
        typeof value.payload.detail !== "string" ||
        !Number.isInteger(value.payload.attempt) ||
        !Array.isArray(value.payload.provenance)
      )
        throw new Error("Invalid tool event.");
      break;
    case "run.started":
    case "run.completed":
    case "run.failed":
    case "run.cancelled":
      if (
        value.payload.detail !== null &&
        typeof value.payload.detail !== "string"
      ) {
        throw new Error("The event stream returned invalid run data.");
      }
      break;
    case "usage.updated":
      if (
        !["provider", "unavailable"].includes(value.payload.source) ||
        [
          value.payload.input_tokens,
          value.payload.output_tokens,
          value.payload.total_tokens,
        ].some((v) => v !== null && (!Number.isInteger(v) || v < 0))
      ) {
        throw new Error("The event stream returned invalid usage data.");
      }
      break;
    default:
      throw new Error("The event stream returned an unsupported event.");
  }
  return value;
}
