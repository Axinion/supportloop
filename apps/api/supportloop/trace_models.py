"""Bounded execution metadata. No prompts, answer text, notes or raw errors."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TraceModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TraceStamp(TraceModel):
    schema_version: Literal[1] = 1
    trace_id: UUID
    span_id: UUID
    parent_span_id: UUID | None
    elapsed_ms: int | None = Field(default=None, ge=0)
    duration_ms: int | None = Field(default=None, ge=0)
    timing_source: Literal["monotonic", "unavailable"]
    execution_mode: Literal["runtime", "controlled_test", "historical"]
    decision: str | None = None
    source_ids: list[str] = Field(default_factory=list, max_length=24)
    authorization: Literal[
        "owner_scoped", "canonical_sources_checked", "exact_confirmation_checked"
    ] = "owner_scoped"
    provider_status: Literal[
        "not_recorded", "not_used", "completed", "failed", "cancelled"
    ] = "not_recorded"


class SourceRef(TraceModel):
    id: str
    version: int
    checksum: str


class TraceSummary(TraceModel):
    trace_id: UUID
    session_id: UUID
    turn_id: UUID
    retry_of: UUID | None
    status: Literal["pending", "running", "completed", "failed", "cancelled"]
    response_kind: str
    mode: Literal["chat", "voice"]
    created_at: datetime
    completed_at: datetime | None
    execution_mode: Literal["runtime", "controlled_test", "historical"]
    duration_ms: int | None
    timing_source: Literal["monotonic", "unavailable"]
    legacy_wall_ms: int | None
    decision: str | None
    error_class: str | None
    recovery_hint: str | None
    last_sequence: int
    sources: list[SourceRef]
    usage_source: Literal["provider", "unavailable"]
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    paid_rate_estimate_usd: float | None


class TraceStats(TraceModel):
    sample_size: int
    measured_count: int
    completed: int
    failed: int
    cancelled: int
    active: int
    p50_ms: float | None
    p95_ms: float | None
    scope: Literal[
        "current session generation; selected filters; monotonic completed measurements"
    ] = "current session generation; selected filters; monotonic completed measurements"


class TracePage(TraceModel):
    items: list[TraceSummary]
    next_cursor: UUID | None
    stats: TraceStats


class RecordedEvent(TraceModel):
    sequence: int
    timestamp: datetime
    type: str
    label: str
    trace: TraceStamp | None
    tool: str | None = None
    attempt: int | None = None
    source_ids: list[str] = Field(default_factory=list)


class TraceRecording(TraceModel):
    schema_version: Literal[1] = 1
    provenance: Literal["read_only_recording"] = "read_only_recording"
    summary: TraceSummary
    events: list[RecordedEvent]
    next_after: int | None
    snapshot_sequence: int
    safety: str = "GET-only execution metadata. Message text, prompts, private notes and credentials are excluded. No provider or tool executes."
