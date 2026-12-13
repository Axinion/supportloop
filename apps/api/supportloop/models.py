from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from .trace_models import TraceStamp

Mode = Literal["chat", "voice"]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Scenario(Model):
    id: str
    name: str
    tier: Literal["Starter", "Pro", "Enterprise"]
    title: str
    description: str
    opening: str


class CreateSession(Model):
    scenario_id: Literal["D01", "D02", "D03", "D04", "D05", "D06"] = "D01"
    request_id: UUID


class Mutation(Model):
    request_id: UUID
    expected_version: int = Field(ge=0)


class SaveMessage(Mutation):
    text: str = Field(min_length=1, max_length=4000)
    mode: Mode = "chat"


class ResetSession(Mutation):
    scenario_id: Literal["D01", "D02", "D03", "D04", "D05", "D06"]


class SetMode(Mutation):
    mode: Mode


class Citation(Model):
    id: str
    version: int
    title: str
    section: str
    text: str
    checksum: str
    effective_from: str
    effective_to: str | None


class Message(Model):
    author_kind: Literal["customer", "ai", "human"] | None = None
    citations: list[Citation] = Field(default_factory=list)
    run_id: UUID | None = None
    id: UUID
    text: str
    role: Literal["user", "assistant", "system"]
    mode: Mode
    status: Literal["saved", "completed", "interrupted"]
    created_at: datetime


class RunView(Model):
    voice_metrics: dict = Field(default_factory=dict)
    grounding: dict = Field(default_factory=dict)
    id: UUID
    session_id: UUID
    turn_id: UUID
    status: Literal["pending", "running", "completed", "failed", "cancelled"]
    version: int
    generation: int
    created_at: datetime
    completed_at: datetime | None
    model: str | None
    output_text: str
    error_code: str | None
    error_detail: str | None
    provider_ttft_ms: int | None
    release_ms: int | None
    total_ms: int | None
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    paid_estimate_usd: float | None
    usage_source: str | None
    finish_reason: str | None
    response_kind: Literal["model", "policy_hold", "grounded", "tools"]
    failure_mode: Literal["timeout", "rate_limit"] | None = None


class Proposal(Model):
    id: UUID
    customer: str
    invoice: str
    amount_cents: int = Field(gt=0)
    currency: Literal["USD"]
    action: Literal["refund"] = "refund"
    expires_at: datetime
    version: int = Field(ge=1)
    generation: int = Field(ge=0)


class VerifyIdentity(Mutation):
    challenge_id: UUID
    code: str = Field(min_length=1, max_length=32)


class ConfirmAction(Mutation):
    proposal: Proposal
    failure_mode: Literal["lost_response"] | None = None


class ReferenceStatus(Mutation):
    unresolved: Literal[True]


class ChallengeCard(Model):
    id: UUID
    code: str
    expires_at: datetime
    session: "Session"


class StartRun(SaveMessage):
    tool_failure: Literal["persistent_timeout", "rate_limit"] | None = None
    failure_mode: Literal["timeout", "rate_limit"] | None = None


class TicketAudit(Model):
    sequence: int
    version: int
    kind: str
    actor: Literal["customer", "demo_agent", "system"]
    detail: str
    created_at: datetime


class Handoff(Model):
    issue: str
    verified: bool
    evidence_ids: list[str]
    attempted_steps: list[str]
    unresolved_questions: list[str]
    reason: str
    provenance: Literal["synthetic_demo"] = "synthetic_demo"


class Ticket(Model):
    id: UUID
    session_id: UUID
    generation: int
    version: int
    status: Literal["open", "queued", "assigned", "in_progress", "resolved", "reopened"]
    priority: Literal["low", "normal", "high"]
    reason: str
    assignee: Literal["demo_agent"] | None
    handoff: Handoff
    resolution: str | None
    feedback: Literal["helpful", "unhelpful"] | None
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
    history: list[TicketAudit] = Field(default_factory=list)
    simulated: Literal[True] = True


class TicketNote(Model):
    id: UUID
    text: str
    created_at: datetime


class AgentTicket(Ticket):
    internal_notes: list[TicketNote] = Field(default_factory=list)


class RequestHandoff(Mutation):
    issue: str = Field(min_length=1, max_length=500)


class AgentAccessRequest(Mutation):
    accept_simulated_role: Literal[True]


class AgentAccess(Model):
    session_id: UUID
    role: Literal["demo_agent"] = "demo_agent"
    expires_at: datetime


class TicketCommand(Mutation):
    expected_ticket_version: int = Field(ge=1)
    action: Literal[
        "assign",
        "takeover",
        "return_ai",
        "resolve",
        "reopen",
        "priority",
        "note",
        "reply",
        "message",
        "feedback",
    ]
    text: str | None = Field(default=None, min_length=1, max_length=4000)
    priority: Literal["low", "normal", "high"] | None = None
    feedback: Literal["helpful", "unhelpful"] | None = None


class Session(Model):
    control_mode: Literal["ai", "human"] = "ai"
    ticket: Ticket | None = None
    verified: bool = False
    proposal: Proposal | None = None
    actions: list[dict] = Field(default_factory=list)
    id: UUID
    scenario: Scenario
    mode: Mode
    version: int
    generation: int
    created_at: datetime
    updated_at: datetime
    expires_at: datetime
    messages: list[Message]
    last_run: RunView | None = None


class Capabilities(Model):
    recorded_traces: bool = True
    human_handoff: bool = True
    persistence: bool = True
    assistant: bool = True
    failure_controls: bool = False
    voice: bool = False
    speech_engine: str | None = None


class AgentWorkspace(Model):
    session: Session
    tickets: list[AgentTicket]
    access: AgentAccess


class Trace(Model):
    dispatch_budget: dict = Field(default_factory=dict)
    reconciliation: str = "unavailable"
    retention_enabled: bool = False
    tool_events: list[dict] = Field(default_factory=list)
    session_version: int
    saved_messages: int
    model: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    estimated_cost_usd: float | None = None
    last_run: RunView | None = None
    prompt_version: str | None = None
    prompt: list[dict] = Field(default_factory=list)
    system_prompt: str | None = None
    rate_date: str = "2026-11-30"


class EventEnvelope(Model):
    trace: TraceStamp | None = None
    schemaVersion: Literal[1] = 1
    sessionId: UUID
    runId: UUID
    turnId: UUID
    sequence: int = Field(ge=1)
    timestamp: datetime


class StepPayload(Model):
    step_id: str
    label: str


class AnswerPayload(Model):
    text: str
    source_ids: list[str] = Field(default_factory=list)


class LifecyclePayload(Model):
    detail: str | None = None


class StepEvent(EventEnvelope):
    type: Literal["step.started", "step.completed", "step.failed"]
    payload: StepPayload


class AnswerEvent(EventEnvelope):
    type: Literal["answer.delta", "answer.completed"]
    payload: AnswerPayload


class UsagePayload(Model):
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    paid_estimate_usd: float | None = None
    source: Literal["provider", "unavailable"]


class UsageEvent(EventEnvelope):
    type: Literal["usage.updated"]
    payload: UsagePayload


class ToolPayload(Model):
    name: Literal[
        "verify_identity",
        "get_subscription",
        "get_contract",
        "search_support_docs",
        "propose_refund",
        "execute_support_action",
        "create_escalation",
    ]
    attempt: int = Field(ge=1, le=2)
    detail: str
    provenance: list[str] = Field(default_factory=list)


class ToolEvent(EventEnvelope):
    type: Literal["tool.started", "tool.completed", "tool.failed"]
    payload: ToolPayload


class LifecycleEvent(EventEnvelope):
    type: Literal["run.started", "run.completed", "run.failed", "run.cancelled"]
    payload: LifecyclePayload


RunEvent = Annotated[
    StepEvent | AnswerEvent | LifecycleEvent | UsageEvent | ToolEvent,
    Field(discriminator="type"),
]
