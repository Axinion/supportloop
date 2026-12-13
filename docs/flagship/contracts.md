# Protected contracts and fixture vocabulary

December 9, 2026. This is a baseline inventory, not a new API or permission model. [Machine-readable routes, event names and source hashes](evidence/phase-00/baseline.json) pin the audited source. The generated OpenAPI exactly matched `packages/shared/openapi.json`; no schema regeneration was written.

## Application and API surface

The built client has one served application URL, `/`. Conversation, Knowledge, Session details, scenario selection and Help are local state/dialogs, not separate routed workspaces. Inspect is a nonmodal fixed panel. The backend serves `/assets` and `/voice-capture.js`. No ticket inbox, agent role, evaluation, incident, simulation or settings API exists.

| Contract                     | Operations                                                                                                                |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| Public process/configuration | GET `/health`, `/ready`, `/api/capabilities`, `/api/scenarios`                                                            |
| Session                      | POST `/api/sessions`; GET `/api/sessions/{session_id}`                                                                    |
| Versioned session mutations  | POST `/api/sessions/{session_id}/messages`, `/reset`, `/mode`, `/challenge`, `/verify`, `/reference`, `/confirm`, `/runs` |
| Run/recovery                 | GET `/api/runs/{run_id}`, `/api/runs/{run_id}/events?after=…`; POST `/api/runs/{run_id}/cancel`, `/retry`                 |
| Evidence/diagnostics         | GET `/api/sources/{source_id}?session_id=…&version=…`; GET `/api/sessions/{session_id}/traces`                            |
| Voice                        | WS `/api/sessions/{session_id}/voice`                                                                                     |

`api.ts` owns same-origin credentials, client header, sanitized HTTP failures and runtime event validation. `use-chat.ts` owns the persisted request specification, request UUID, cursor, gap/duplicate detection, bounded reconnect, epoch cancellation, Stop, Retry and exact confirmation. `use-voice.ts` owns input/output signal data, epoch/run/sequence validation, mode suspension, explicit End and resource cleanup. Keep these behind presentation components. `account-controls.tsx` handles the dedicated one-use verification field and complete proposal payload; free text or voice never confirms an action.

## State and authority

| Boundary             | Baseline behavior                                                                                                                                                              | Existing protecting tests (full integration unless specified)                                                                                                                                                |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Session ownership    | 64-character HttpOnly SameSite owner cookie; only hash in DB; Secure in production; owner, normal 24-hour expiry and hard seven-day age checks                                 | `test_sessions.SessionAcceptance.test_owner_isolation_all_routes`, `test_validation_csrf_and_sources`; `test_resilience.RecoveryAcceptance.test_global_session_cap_and_maximum_age_before_scheduled_cleanup` |
| Mutation concurrency | Request UUID/fingerprint, expected version, generation, locks; one active run per session; reset affects only owned snapshot                                                   | `test_runs.StreamingAcceptance.test_concurrent_submission_is_one_user_message_and_one_provider_call`, `test_obsolete_generation_cannot_append_or_advance_session`; session reset/retry cases                 |
| Durable stream       | `pending → running → completed/failed/cancelled`; events persist before SSE delivery, positive ordered sequences; partial answer saved on interruption                         | Run stream/replay, Stop, reset, mode, retry and abandoned-lease cases in `test_runs.py`                                                                                                                      |
| Action authorization | Verification and trusted tier; exact unexpired proposal binds customer/invoice/amount/currency/version/generation/mode/facts/policy; atomic receipt + facts + message + events | Account exact-confirmation/concurrency, tamper/expiry, restricted-read, lost-response and late-proposal tests in `test_account_tools.py`                                                                     |
| Evidence             | 768-dimensional vector + PostgreSQL keyword ranks, RRF; prefiltered tier/date/version; top eight, similarity/lexical heuristic; exact canonical title/text/checksum            | `test_grounding.py`; `test_delivery.TopicCoverage` (four offline cases); manifest and conflicting/injection tests (two offline cases)                                                                        |
| Voice                | Origin/owner/mode/lease gate; one recognizer; input 16 kHz PCM; output epoch/run/sequence; approved current text only; explicit End before close                               | `test_voice.VoiceAcceptance`; two offline `SpeechBoundary` guards; `scripts/phase-5/test-audio.mjs`; `scripts/phase-6/test-voice-recovery.mjs`                                                               |
| Availability/quota   | At most 100 combined dispatch reservations/day, six/minute; two active runs globally; no paid fallback; sanitized errors                                                       | DurableBudget and RecoveryAcceptance tests; five offline AdmissionBounds cases; provider MockTransport tests; `scripts/phase-7/test-api-recovery.mjs`                                                        |

Current durable event envelope: `schemaVersion=1`, session/run/turn UUIDs, positive sequence, timestamp, discriminated type and payload. Thirteen implemented names: `run.started/completed/failed/cancelled`, `step.started/completed/failed`, `tool.started/completed/failed`, `answer.delta/completed`, `usage.updated`. Tool names are a closed union. Proposed roadmap trace/span, retrieval and escalation event types are future work; do not pretend they already exist.

Voice wire controls and transcript/audio messages are a separate protocol, not extra durable event types. Raw microphone PCM stays in memory. Final recognized transcripts become normal saved messages. Client playback and local queue-clear times are client reported, not acoustic measurements.

## Schema, permissions and retention

Eight checked-in migrations create/evolve 14 private tables: sessions, customer_snapshots, messages, operations, runs, run_events, provider_budget, knowledge_chunks, embedding_budget, identity_challenges, action_proposals, action_ledger, dispatch_budget, dispatch_minutes. pgvector lives in `extensions`; earlier extension setup is not fully reproduced by these eight files. The retention migration also needs `pg_cron` and Supabase roles. Preserve applied migrations byte-for-byte; hashes are recorded in the baseline.

RLS is enabled and schema/table/function access revoked from PUBLIC/anon/authenticated. The API uses its privileged server connection and explicit ownership gates; there is no Supabase browser client or production customer authentication. Browser-selected demo scenario/tier never authorizes access. Agent/engineering roles currently do not exist. A workspace selector in Phase 01 must not grant server permissions.

Normal session/cookie lifetime is 24 hours; application hard maximum is seven days. Challenges/proposals expire after five minutes. The checked-in five-minute cleanup deletes bounded expired sessions and cascades associated data, cancels expired proposals and prunes counters. Live receipts and replay remain until expiry. The current hosted Cron schedule was not queried in this audit. Application cleanup makes no backup/provider-log deletion claim. No retention policy change is proposed.

## Provenance and metric definitions

| Label      | Meaning                                                                                                                                                                    |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Live       | Actual execution against configured services; fictional account domain still applies. Never silently enter from fixture mode.                                              |
| Fixture    | Deterministic synthetic state, no real identity, payment, agent or provider result. Phase 00's browser interception is test scaffolding, not a shipped fixture mode.       |
| Replay     | Read-only presentation of an immutable recorded outcome. Existing SSE reconnect can start a **pending** run; it is recovery, not the future side-effect-free trace player. |
| Simulation | New bounded synthetic scenario execution with isolated state, seed and separate run identity. Not implemented as a product yet.                                            |

Existing metrics: provider first token = server provider stream to first delta; first saved answer = run creation to start of first persistence transaction; browser first streamed display = first delta receipt in that connection; total = server run to terminal transaction; voice preparation = synthesis/revalidation; scheduled audio = browser scheduling; queue clear = local cleanup. Durations have different boundaries. Token fields are provider reported or unavailable. Paid-rate estimate is a dated hypothetical comparison, not observed spending. Database reservation counters count attempts, not model accuracy or every provider quota unit. Fixture metrics must be explicit synthetic values or unavailable, never fake live zeroes.

The policy/account fixture clock remains **November 28, 2026** (`grounding.FIXTURE_DATE` and `account_tools.CLOCK`); expiry uses real wall-clock time. UI fixture captures have synthetic fixed timestamps and must not be used to validate current expiry. Preserve both clocks independently.

## Reusable scenario catalogue

[fixture-scenarios.json](fixture-scenarios.json) defines role, provenance, source fixture, expected branch and allowed use. D01–D06 are existing customer fixtures. Agent/engineering examples are explicitly planned fixtures; there is no functioning backend role or queue yet. Future fixture mode may display seeded outcomes read-only and must disclose that it does not persist actions. Test harnesses do not provide security or action-commit acceptance.

Run `scripts/flagship/check-baseline.py` for the existing 16 offline guards with dotenv, credentials and connections disabled. For the protected database contracts, run the original complete suite only after configuring an isolated migrated/seeded PostgreSQL target and local API. The suite mutates copied sessions, quota rows and other test state; some tests temporarily update session expiry broadly. A production demo connection is unsuitable even if some transactions roll back.

## Phase 02 additive contracts

The original 24-file baseline manifest is immutable. `check-ui-contracts.py` now preserves 22 assets byte-for-byte and separately verifies that all original 21 OpenAPI paths and model fields remain unchanged after stripping only reviewed new optional fields: `Session.control_mode/ticket`, `Message.author_kind` and `Capabilities.human_handoff`. Six new paths implement handoff, public tracking/commands, explicit agent capability and private agent workspace/commands. The generated schema must equal the current FastAPI export. No old request contract was loosened or removed.

An agent capability is separate from owner identity, opaque/HttpOnly, hash-only at rest, and bound to the current owner/session/generation/expiry. Explicit fictional role acceptance is required; browser navigation is not authorization. Reset revokes it and stale role-grant replay cannot restore it. The demo has one case per session generation, never a cross-owner global queue.

Session → ticket → run lock order, two expected versions and the existing hashed UUID ledger guard concurrent/retried commands. Private notes never enter public session/ticket/history/trace/model/voice data. Takeover atomically cancels current AI work, invalidates pending proposals and the voice epoch, and revokes AI reply authority at reservation/claim/write/tool/voice gates. Returning to AI starts no run. Exact original account-action confirmation remains mandatory.

All new records cascade through the original session expiry/retention. Bounded operations/history/notes prevent an unbounded inbox. Real DB coverage is in `test_tickets.py`; the actual local browser journey is `scripts/flagship/phase-02-browser.mjs`. Their controlled providers and synthetic embeddings validate engineering contracts rather than model performance. See [Phase 02](phase-02.md) for measured outcomes and [local integration](local-integration.md) for safe reproduction.

## Phase 03 additive contracts and completed UI gate

The 27 Phase 02 paths/models are preserved after removing only the reviewed new optional `Capabilities.recorded_traces` and event `trace` fields for comparison. Three new GET paths expose session-scoped run pages, terminal event pages and summary export. Nine prior migration hashes remain unchanged. `RunEvent.schemaVersion` stays 1 with the same discriminated event types and payloads; `TraceStamp.schema_version=1` versions the optional metadata separately. Existing transport hooks and API client remain byte-identical.

Read-only replay is distinct from SSE recovery: it starts a read-only repeatable-read DB transaction, checks owner/expiry/current generation, accepts only terminal runs, pages at most 100 ordered events up to a fixed high-water mark and never calls engine get/start/recover/write, model or tools. It exports a bounded allowlist with no raw prompts, token text, credentials, notes or free-form provider errors. Source references retain canonical ID/version/checksum authorization. Old/unmatched process clocks leave timings unavailable; only completed monotonic measurements enter latency percentiles with explicit denominators.

Real DB tests pass, including unchanged canonical state/one action receipt across recorded replay and export. Metadata adds no new event rows, and token-delta stamps are omitted to avoid repeated storage. The new index/clock column shares original session retention; no retention is extended.

Browser interaction and visual review now pass: 50 assertions and 15 captures, including zero replay POST/SSE, bounded paging, actual scroll reachability and focus restoration. The owner explicitly approved the opt-in moderate profile; conservative defaults remain unchanged. Earlier stopped attempts are historical evidence. Stop before Phase 04 for owner approval. See [Phase 03](phase-03.md) and [low-memory workflow](low-memory.md).

## Phase 04 evaluation boundary

Evaluation runs offline against authored versioned cases and imported compact public artifacts; it adds no backend route, migration, dependency or runtime policy change. `check-evaluation.py` additionally pins all 27 Phase 03 runtime/schema files, including ten migrations. The measured PostgreSQL scorer runs only against the disposable loopback target in a verified-TLS read-only transaction and is checked against existing runtime lexical scores. The small lexical TF-IDF/RRF control is explicitly not a real-Gemini comparison.

Frozen scenario-family splits, case/corpus/test hashes, source/config protocol and deterministic core outputs govern research reproducibility. Unavailable model/action metrics stay null; human review is pending and repeated held-out execution after an evaluator defect is disclosed. Public artifact exports omit restricted source passages and all operational/private session data. CLI/client CSVs escape spreadsheet formulas; case paging/rank windows and report size are bounded. [Dataset card](evaluation/DATASET_CARD.md), [research report](evaluation/RESEARCH_REPORT.md) and [Phase 04](phase-04.md) state the actual results and acceptance limits.
