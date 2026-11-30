# Phase 2 streaming chat • November 29, 2026

**Implemented and verified locally with real Gemini and Supabase.** Hosted streaming acceptance still depends on the existing Render/repository access gate.

## Delivered behavior

| Area | Result |
| --- | --- |
| Model streaming | Gemini 3.1 Flash-Lite produces incremental text through POST fetch-based SSE. Application steps and provider text are separate typed events. Thought text is excluded. |
| Durable runs | A user message, run reservation and request ledger commit together before provider dispatch. The worker generates independently of the reader. Answer deltas and terminal outcomes commit to Postgres before delivery. |
| Reconnect | Authorized GET replay accepts a sequence cursor. The browser deduplicates IDs, rejects gaps, makes three bounded reconnect attempts and offers manual reconnect afterward. Reload restores an active run from saved events. |
| Cancellation | Stop invalidates the exact owned run and cancels its local provider task, even when the caller has an earlier observed session version. Released partial text is saved as interrupted. Reset and mode changes cancel before mutating session state. Obsolete generation/version/mode callbacks cannot append messages or advance current session state. |
| Retry | Retrying a failed or cancelled latest answer reserves a new run against the existing question. Reusing that retry request replays the same result. An older failed answer with a later response returns a conflict. |
| Recovery | Safe timeout, rate-limit, quota, unavailable and configuration states preserve the question. Stale worker leases are marked interrupted when accessed after 90 seconds or scanned during a new reservation. |
| Observability | Owner-scoped trace drawer shows reported token usage, provider first-token time, first server release, browser first display, total duration, finish reason and a paid-rate comparison. Prepared prompt snapshots retain the sanitized system and conversation text used for dispatch. Missing values remain unavailable. |
| Bounds | One active run per session, two globally, 20 questions per session, 512 output tokens, 4,000 output characters, 40-second generation deadline, 25-second provider read timeout. Durable application quota reserves at most 100 dispatches per Pacific day and can be configured downward. |
| Development controls | A session request can simulate timeout or rate limit with ENABLE_DEMO_FAILURES=yes. Production always rejects injected failures. Simulation is labeled and incurs no provider call. |

The legacy message-save endpoints and Phase 1 ownership, reset and mode contracts remain available.

## Verification evidence

| Check | Result |
| --- | --- |
| Session suite | Eight existing HTTP/database acceptance tests passed against the local API. |
| Run suite | All thirteen deterministic-provider/database acceptance cases passed in the final run, including concurrent duplicate requests, contiguous replay, owner rejection, partial cancellation with an earlier observed session version, reset/mode races, retry idempotency, stale leases, obsolete callbacks, policy holds, redaction, quota exhaustion and two-run admission. |
| HTTP adapter suite | Two tests passed with a local HTTP transport. They verify the saved system snapshot becomes systemInstruction, reasoning text is filtered, usage is read correctly, and 429 bodies are excluded from exposed errors. |
| Real smoke, first sample | Two separately arriving deltas at 4,501 and 5,223 ms. Reader intentionally disconnected, then replay was contiguous and the answer matched the two canonical messages. Provider first token 630 ms, first server release 3,226 ms, total 9,773 ms. Reported 137 input / 194 output / 331 total tokens. |
| Real smoke, final snapshot adapter | Two separately arriving deltas at 4,814 and 5,701 ms. Replay and persistence passed. Provider first token 536 ms, first server release 3,199 ms, total 11,170 ms. Reported 137 input / 182 output / 319 total tokens. Paid-rate comparison $0.00030725. |
| Browser walkthrough | An injected rate limit showed a saved question and Retry answer. The retry produced a real greeting without duplicating the question. A second live answer was restored after page reload, then stopped and saved as an interrupted partial. A subsequent general question completed. Diagnostics reported 183 input / 229 output tokens, 621 ms provider first token and 10,852 ms total for that completed run. A final injected-timeout request was stopped immediately after reservation, before the session refresh finished. The saved trace confirmed cancelled status and no provider usage. Mobile width was checked at 390 pixels without horizontal overflow. |
| Build and quality | TypeScript/Vite production build, Ruff checks, Prettier/Ruff formatting, dependency checks and schema generation passed. Migrations recognized all three checked-in files as already applied and unchanged. Browser assets and reports were checked for configured credential values. |

The first-server-release field is stamped at the start of the first delta persistence transaction. It precedes database commit and network delivery. Browser first display is measured separately.

These are small local samples using a remote database, rather than a benchmark distribution. They include database persistence and event delivery overhead. A cold Render service, hosted SSE proxy, and the Docker image remain untested. Provider usage is reported metadata. The dollar amount is a comparison at published paid rates, and actual invoice spending is unavailable through these calls. [Gemini pricing checked November 29](https://ai.google.dev/gemini-api/docs/pricing)

An intermediate smoke attempt exposed an uninitialized terminal variable when replay returned no frames. The smoke client was corrected and the final live run passed. Initial deterministic tests also caught a missing pending status on run insertion, which was corrected before the passing suites.

Seven informational database advisor findings reflect RLS-enabled private tables without public policies, including the new provider budget. Browser roles have no schema/table privileges and the API checks ownership. The advisor returned no warning/error findings. [Supabase advisor explanation](https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy)

## Files and contracts

- Backend orchestration and transport are in apps/api/supportloop/runs.py and provider.py.
- Shared session helpers moved to sessions.py so all routes reuse the same ownership/version checks.
- main.py exposes start, replay, read, cancel and retry routes and sanitized trace snapshots.
- models.py and packages/shared contain the expanded Pydantic/OpenAPI/TypeScript contracts.
- apps/web/src/use-chat.ts owns stream parsing, reconnect cursors and cancellation. main.tsx renders real progress, partial/final answers, recovery controls and measured diagnostics.
- db/migrations/20261129135042_streaming_runs.sql adds run state, message linkage, admission constraints and the private provider budget.
- scripts/phase-2/live-smoke.py provides the one-request external check.
- README.md, .env.example, requirements, Dockerfile's existing build path and render.yaml document the runtime and deployment settings.

## Grounding and remaining limits

Public sample guides remain inspectable, but model policy grounding is scheduled for Phase 3. A conservative keyword hold applies when recent user context includes support-policy topics. It releases a labeled integration-pending answer without a model request, token usage or cost estimate. This can hold unrelated follow-up questions while those topics remain in the context window. It is an interim guard, with no calibrated retrieval, verified policy citations, identity checks or account tools.

Completed messages and questions are reconstructed from the latest 12 relevant records, with a 2,000-character limit per record. Interrupted assistant output is retained in the conversation and omitted from provider context. This is bounded conversational memory. Semantic summaries and full fact provenance remain later work.

Graceful stop closes provider tasks in the single-worker deployment. After process loss, an in-flight generation is reconciled through its lease and can be explicitly retried. It cannot continue mid-token. Expired-session deletion and broader public abuse controls remain in the retention/resilience phase.

Existing development records created before system-prompt snapshots were added can show an unavailable system prompt. New runs retain the exact prepared snapshot. The legacy Phase 1 message-save endpoint still records messages without creating a model run.

## Readiness and access

Local Phase 3 work is ready on request. All required local account settings are already present. No new account setup, plan change or billing activation was needed.

Public deployment still needs a connected authorized Render workspace and a source repository accessible to it. No Render tools or repository remote are currently configured. Before publication, verify the no-card Free workspace, build the prepared image and repeat owner isolation, SSE cancellation/replay, Secure cookie and cold-start checks on the actual HTTPS URL.

Grounding, account/action orchestration, physical voice and hosted speech performance remain later acceptance gates. [Phase 3 continuation](PHASE_3_PROMPT.md)
