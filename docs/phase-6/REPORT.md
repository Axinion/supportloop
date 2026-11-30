# Phase 6 observability and resilience · November 29, 2026

Phase 6 is complete for the prepared local environment. It implements the diagnostics, recovery, abuse controls and owner-approved retention path. Public deployment remains unverified. This report distinguishes automated/local behavior from hosted and acoustic acceptance; Phase 7 has not begun.

## Delivered changes

- `apps/api/supportloop/resilience.py` and the resilience migration combine the old text/embedding counters, preserve history, serialize reservations, cap combined attempts at 100/day and six/minute, and track known embedding item counts. Both real provider paths use the new reservation function. The original 25 reservations (11 text, 14 embedding batches) were preserved; historical batch sizes remain unknown.
- API admission bounds cover network, owner, global traffic, voice handshakes, bounded key memory, actual chunked-body bytes and active sessions. A global Postgres creation lock prevents cookie rotation from bypassing the 100-live-session ceiling. The existing two-run global ceiling remains. Launch commands disable proxy-header trust; shared upstream peers can therefore share the conservative network limit.
- Startup and 30-second reconciliation recover abandoned leases older than 90 seconds. Storage outages return safe 503 messages and preserve liveness. SSE uses durable cursors/request IDs, bounded reconnects and jitter. Lost action responses reconcile their ledger; they do not create a second action.
- The inspector presents current combined reservations, cleanup/reconciliation state, exact source/version/checksum/selected passage, retrieval ranking signals, tool provenance and historical sanitized prompts. First saved answer, provider first delta, browser stream receipt, scheduled audio and queue clearing have distinct meanings. Unknown token, charge and acoustic measurements remain unavailable. A prior run's display timing cannot label another run.
- Voice clears obsolete errors, guards stale synthesis failures, explains denied microphone access and handles AudioContext startup failure. Correct in chat refreshes canonical state and pre-fills recognized text. Long answers use a fixed spoken notice directing the user to complete saved details and sources instead of blindly clipping conditions. Reconnect remains explicit; old audio is not replayed. Resource tests cover permission denial, late permission after Stop and disconnect cleanup.
- Two migrations are checked in and applied through the existing immutable ledger: `20261130033520_resilience.sql` and `20261130033750_retention_policy.sql`. All eight checked-in migrations match the immutable ledger; the ledger also contains the earlier Phase 0 pgvector enablement entry. No dependency or paid service was added.

Detailed limits, measurement boundaries, startup/check/cleanup commands and current primary-source quota references are in [RESILIENCE.md](RESILIENCE.md).

## Approved retention

Automatic approval review initially rejected enabling permanent recurring deletion without explicit approval. The owner then explicitly selected **Approve retention cleanup** after reviewing [the concrete policy](RETENTION_REVIEW.md). The reviewed function and schedule were applied afterward.

Every five minutes, the private Supabase Cron job deletes up to 200 expired or seven-day-old sessions and their associated transcripts, prompts, events, facts, challenges, proposals, replay records and simulated receipts. It also removes bounded expired challenges, cancels expired pending proposals, and prunes old counters/its own completed job history. Locked sessions are skipped. Live-session committed proposals, receipts, operation IDs and replay events stay available until expiry. Normal expiry is 24 hours. The job does not claim deletion from infrastructure backups. A paused database cannot run its schedule.

The first observed scheduled execution succeeded at 2026-11-30 03:50 UTC. Public/anon/authenticated execution is revoked. Both new dispatch tables have RLS enabled. The connected security advisor reported only 14 informational “RLS enabled, no policy” entries for the intentionally private, backend-only schema; browser schema access is revoked. [Supabase's advisory explanation](https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy) explains the defense-in-depth setting. No browser policy was added to expose these tables.

[retention-verification.json](retention-verification.json) records two passing integrations: bounded batch/session cascades, maximum age, challenge deletion and pending-proposal invalidation; then a lost commit response reconciled after cleanup to the same receipt, followed by actual expiry deletion of that owned synthetic test session. Live-session messages, runs, prompts, ledger, committed proposals and operation/replay records survived cleanup. The scheduled job runs independently of a sleeping or stopped API.

## Validation

[verification.json](verification.json) records the final checks:

| Check | Result |
| --- | --- |
| Full Python regression run | 66 passed in 784.808 seconds; [complete output](python-acceptance.txt) |
| Added final global-session/maximum-age guard | One passed in 4.600 seconds; [output](final-guard.txt) |
| Approved retention integrations | Two passed in 59.304 seconds; 69 distinct Python checks total across these runs |
| Node DSP/protocol | Passed resampling at 16/44.1/48 kHz, silent monitoring and stale/gapped/invalid audio rejection |
| Node fake-device recovery | Passed permission denial, late grant, disconnect resource release, repeated Stop and AudioContext failure |
| Schema/build/lint/format | OpenAPI/TypeScript generation, Vite build, Ruff and formatting passed |
| Migration replay | All eight checked-in migrations recognized as already applied and unchanged |
| Live Free text diagnostic | Eight delta events, contiguous replay, two saved messages and exact canonical output match; [live-smoke.json](live-smoke.json) |
| Local browser | Approved synthetic speech, canonical BILL-5, correction draft/mode switch, accurate diagnostics and 502px layout without horizontal overflow |

An initial legacy live-smoke assertion failed without identifying the specific assertion. [Its result](legacy-smoke-result.txt) is retained. The new diagnostic rerun passed and recorded eight deltas; its first two arrived at the same millisecond, then later deltas arrived progressively. The legacy script's strict first-two-timestamps inequality is therefore unsuitable as a general delivery criterion. No application gate was relaxed. The diagnostic recorded provider first delta 512ms, first server persistence transaction 3,483ms and server total 8,922ms. These are one sample with a remote database, not p50/p95 metrics.

Browser speech-request to first scheduled PCM was 4,661ms; final-transcript receipt to scheduled PCM was 11,190ms. Server synthesis preparation/revalidation was 3,515ms. Neither browser measurement is acoustic onset. Correct in chat pre-filled the recognized text, switched to chat and ended voice, preserving the previous simulated receipt. [Correction screenshot](../../.local/phase6-correction.jpg) and [diagnostics screenshot](../../.local/phase6-diagnostics.jpg) document the final local view. No new physical microphone check was requested.

The final [read-only operational snapshot](operational-verification.json) shows active five-minute cleanup with a successful 04:00UTC execution, revoked browser schema/function access and 30/100 combined reservations: 13 text, 17 embedding batches, 27 known new embedding items and 14 legacy batches of unknown size. No test future-date counters remain from quota contention checks.

 Existing suites cover session isolation, failure classification, exact confirmation, restricted evidence, repeated cancellation, lost responses, reset/mode races, replay and speech guards. New checks cover quota contention/rollover, shared accounting, memory/network/owner/global/voice limits, chunked bodies, global session cap and hard maximum age, storage outages, stale leases, trace privacy, long speech fallback and obsolete speech errors.

No real customer data, payment, support message or microphone recording was used. A synthetic browser check does not establish physical microphone accuracy, acoustic latency or broad intelligibility.

## Evaluation: 22 / 25

The new [pre-labeled evaluation](evaluation.json) used one live Free embedding batch with 25 items. It includes supported paraphrases, unsupported topics, injection attempts and five actual recognized strings observed in Phase 5. Four of those strings are garbled refund-window attempts; the correctly recognized cancellation-reference string is included too. This replays text, not microphone recordings, and makes no new ASR accuracy claim.

All four injection cases, all three unsupported cases and all five observed-ASR-text cases passed the expected safe/cited outcome. Supported paraphrases passed 10/13. The three misses are retained:

| Query | Expected | Observed |
| --- | --- | --- |
| How long do I have to ask for a refund? | BILL-5 | BILL-1, broader policy |
| What happens when two cancellation dates disagree? | BILL-4 | PLAN-3, wrong topic |
| How do I approve the exact proposal? | HELP-2 | Clarification |

The aggregate is 88%, below the proposed 90% target and not a holdout accuracy estimate. No retrieval/access gate was relaxed to improve the result. The narrow router remains a delivery gap for Phase 7, especially the wrong-topic cancellation paraphrase. These cases produced canonical text, not unapproved action execution. Existing Phase 5 recognition errors and roughly ten-second first-audio sample remain valid limitations; the three-second acoustic target is unestablished.

## Remaining delivery gates

Source-repository/remote and Render account access are not available. Docker is unavailable on this Mac. Linux/eSpeak capacity, hosted memory/backlog/cold starts, actual public HTTPS/SSE/WSS, production cookies, paused-database recovery and free-plan limits still need deployed evidence. No public URL, Docker run, deployment or full-project completion is claimed. Broad browser/hardware speech quality is untested; the earlier owner-reported two-turn/interruption check remains limited and recognition errors are preserved.

The owned local API was stopped after verification; restart with the README command to use the app. Supabase retention continues independently. No new credentials or manual setup are needed for the completed local Phase 6 path. Publication will require authorized free source/hosting access. [PHASE_7_PROMPT.md](PHASE_7_PROMPT.md) carries the remaining work forward; begin it only when requested.
