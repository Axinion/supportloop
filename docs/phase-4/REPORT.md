# Phase 4 tool orchestration · November 29, 2026

Implemented locally with real Supabase persistence and fictional tools/actions. Publication remains pending source repository and Render workspace access.

## Delivered behavior

The account path is a bounded, server-controlled plan/act/observe state machine. It adapts to verification state, lookup failure, active contract restrictions, conflicting dates and refund eligibility. At most eight tool invocations occur per run. Model text does not authorize a tool or approve an action. General Gemini chat and hybrid policy retrieval remain available on their own paths.

| Tool | Behavior |
| --- | --- |
| verify_identity | Reads trusted session verification state. Before verification, the run completes with VERIFY_REQUIRED and no private lookup. A dedicated one-use fictional card and code endpoint changes that state. |
| get_subscription | Reads the session's copied invoice/cancellation facts. D06 produces one persisted failed attempt and one bounded retry. Development controls can force persistent timeout or rate limit. |
| get_contract | Checks the backend-derived tier and the contract's active interval at the fixed fixture clock. |
| search_support_docs | Resolves the exact canonical policy ID required by the checked account facts, applies access/date/version filters and verifies the passage in the tool transaction. General policy questions continue using hybrid retrieval. |
| propose_refund | Rechecks eligibility and prepares an expiring proposal for the exact customer, invoice, integer amount/currency, action, proposal version and session generation. It makes no refund. |
| execute_support_action | Rechecks the exact confirmed proposal, current session/mode/version, verified state, fact fingerprint, eligibility and policy checksums under a transaction. The receipt, ledger row, copied account state, final answer and replay events commit together. |
| create_escalation | Records one simulated review ticket per invoice/session generation, with reason and policy provenance. Repeated runs reuse that ticket. |

Typed request/response models cover challenges, verification, proposals and confirmations. Typed tool events contain closed tool names, attempt count, sanitized detail and provenance. Subscription/contract observations use Pydantic result models. No raw challenge values, code-derived fingerprints or hashes enter model prompts or application traces. The hash exists only in the private challenge table. Verification operation records are bound to challenge ID/generation and retain the original outcome on replay.

The browser exposes the fictional verification card, dedicated code input, Continue account check, unresolved-reference review, exact refund confirmation, saved receipts and tool progress. Continuing a verification/reference pause reuses the original user question rather than inserting it twice. The inspector records the tool events for the current user turn, including its continuation and confirmation runs.

## Scenario acceptance

| Scenario | Observed result |
| --- | --- |
| D01 | Verification gates private facts. The resumed chain completes identity, subscription, contract, policy and proposal tools. Confirmation records exactly USD 29 on I01. Concurrent/repeated confirmations return the same committed run/receipt. Repeating the account question returns the existing receipt without a new refund or review. |
| D02 | The active negotiated Enterprise clause selects CONTRACT-1 and creates one simulated review ticket. No refund proposal or refund ledger entry is created. |
| D03 | Verified Starter still cannot read restricted Pro guides. Public tier guidance remains available. |
| D04 | The deliberately mismatched fictional code fails. Only verify_identity runs; private lookup, restricted access and actions remain blocked. |
| D05 | Conflicting dates request a cancellation reference. Explicit acknowledgement that it remains unresolved resumes the question and creates a review containing both dates, without a refund. |
| D06 | The first subscription lookup fails, the second succeeds and the flow proposes the correct I06 refund. Forced persistent timeout and rate limit each stop after two failed reads and create a review without a refund. |

## Verification evidence

- Thirteen account integration cases and one eligibility-boundary case passed across the ten-case initial run and three-case follow-up run. The boundary case also keeps general cancellation guidance outside the refund workflow. It checks the inclusive seven-day window, settlement, future charges, prior action, conflicting dates, currency and active contract override. The integration cases cover scenario branches, concurrent confirmations, duplicate replay, code isolation, owner rejection, consumed and old-generation challenges, amount tampering, expiry, changed invoice facts, mode changes, restricted sources and private retrieval.
- A delayed proposal was held at a test gate while Stop, reset or mode change ran. Each prevented late proposal/action writes. A final Enterprise follow-up passed after adding transaction-level policy verification before ticket commit.
- A lost-response simulation returns 503 only after the first successful commit. Repeating the exact request reconciles the original receipt and leaves one action. Normal HTTP retry/reconnect uses the existing stored request specification.
- The existing 28 grounding/provider/run/session cases passed after integration. Together with 14 new cases, 42 distinct automated cases passed across the broad and targeted runs.
- The browser walkthrough asked for a refund, completed the dedicated fictional identity challenge, resumed the original question, displayed the exact USD 29/I01 proposal, explicitly confirmed it, and showed the simulated receipt. Reload preserved verified state and the same receipt. Four saved messages represented one user question and its verification/proposal/receipt responses.
- One real Gemini smoke passed, receiving the first two deltas at 5,329 and 6,017 ms. Disconnect/replay was contiguous and two canonical messages were saved. Provider first delta was 1,163 ms, first server release 3,972 ms and total duration 9,859 ms. Provider reported 161 input / 191 output / 352 total tokens; paid-rate comparison was $0.00032675. This is one local sample with remote persistence, not a latency distribution or invoice measurement.
- The production build, generated OpenAPI/TypeScript, Ruff and formatting checks passed. All five checked-in migrations are applied and unchanged on repeat. A scan of 34 source, generated, corpus and documentation files found no configured provider key or database URI.
- Supabase security advisor returned twelve informational RLS-without-public-policy notices and no warnings/errors. Direct privilege queries confirmed anon/authenticated cannot SELECT any of the three new tables. The application schema and its tables remain private, with browser roles revoked.

## Cancellation and reconciliation

Every tool transaction reacquires session/run locks and checks active status, mode, generation, version and expiry. A delayed callback cannot prepare a proposal or ticket after cancellation/reset/mode invalidation. Uncommitted proposals are invalidated by a new run, mode change or reset; proposal confirmation also rejects stale conversation versions and expired proposals. Verification remains shared across chat/voice modes until reset.

A committed simulated refund or ticket survives Stop. Stop does not undo a ledger commit. The confirmation transaction commits synchronously, then its durable events replay through the same fetch-based SSE transport. These replayed confirmation events represent a completed atomic action; they are not provider token streaming. Concurrent mutations serialize on the session row. A reset starts a new scenario generation; current-generation actions clear from the UI while earlier ledger records remain scoped to their old generation until retention cleanup.

## Limits and next phase

The fictional code is intentionally displayed to the visitor. This is a demo identity challenge, not production customer authentication. D04 always presents a mismatched card. Code inputs go through a dedicated endpoint rather than chat. A card expires after five minutes and permits one attempt. Refund proposals also expire after five minutes.

Only simulated refunds and review tickets are implemented. Other account requests can receive policy guidance or clarification. D05 accepts an explicit unresolved-reference acknowledgement; it does not ingest external cancellation proof or resolve contradictory dates from free text. A new action proposal requires fresh confirmation. Policy and fixture clocks remain 2026-11-28 as specified.

The account planner uses deterministic guarded branches, not free-form model-selected tools. Its direct policy lookup uses canonical IDs derived from verified facts; it does not claim semantic retrieval evaluation for those decisions. Phase 3's narrow hybrid intent router and evidence limitations still apply to general policy questions. Tool runs make no text-model or embedding request and show unavailable model usage rather than invented tokens/cost.

Live voice, physical audio checks, hosted performance, Docker verification, retention cleanup and broader public-demo controls remain later gates. The current mode-change behavior invalidates an uncommitted proposal; the voice phase must preserve useful context while requiring a fresh valid confirmation boundary. No external payment, email or human support message is sent.

No new Gemini or Supabase setup, billing activation or plan change was needed. Public deployment still needs a source repository and authorized Render access. [Phase 5 handoff](PHASE_5_PROMPT.md).

[Supabase RLS documentation](https://supabase.com/docs/guides/database/postgres/row-level-security) and [changelog](https://supabase.com/changelog) were checked during implementation. [Advisor explanation](https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy).
