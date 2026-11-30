# Phase 6 operating and measurement contract

One FastAPI worker, one origin, private Supabase tables, synthetic accounts. No external queue, monitoring vendor, paid fallback, extra account or new spend was introduced.

## Admission and provider reservations

| Boundary | Limit | Persistence / behavior |
| --- | --- | --- |
| API and readiness HTTP requests | 300/minute process-wide | Fixed monotonic minute; /health and static assets excluded |
| Network peer | 120/minute | Process-random HMAC key; raw IP is not stored |
| Owner cookie | 90/minute | Includes reads, writes and replay; rotating cookies still meets network/global bounds |
| Voice handshakes | 4/minute per owner or peer | Counts rejected attempts; HTTP bounds also apply; one recognizer globally |
| Admission key memory | 4,096 keys | Previous-minute buckets discarded; new keys refused at capacity |
| Actual mutation body | 20,000 bytes, 10 seconds | Counts chunked bytes without relying on Content-Length |
| Live sessions | 100 globally, 12 per owner | Postgres advisory lock serializes creation; idempotent creation replay remains available |
| Active runs | Two globally, one per session | Existing durable admission; 20 questions and 200 operations/session |
| Combined model/embedding reservations | At most 100/day; configurable downward | Postgres row locks; Pacific midnight; failed attempts are not refunded |
| Combined dispatch minute | Six/minute | Durable UTC minute buckets, shared by text and embeddings |
| Embedding batch | At most 32 items | Track known item count separately from HTTP reservations |

The server launch commands disable Uvicorn proxy-header trust. Behind an upstream proxy the peer may be shared, so the network ceiling is deliberately conservative. No spoofable request header is used directly as an identity. Process request buckets reset on restart; provider reservations, session/run ceilings and ownership stay durable. This is a bounded demonstration, not a distributed DDoS defense or proof of provider quota eligibility.

The budget migration carried forward 11 text plus 14 historical embedding reservations into 25 combined reservations; it did not reset current usage. Historical embedding batch sizes were never recorded and remain unknown. The application counts attempted outbound HTTP dispatches. Provider quotas can also depend on model, tokens and individual batch items. Do not equate this count to every Gemini quota unit. Project/model limits and Pacific resets are described in [Google's quota documentation](https://ai.google.dev/gemini-api/docs/rate-limits); the batch method is documented in [the embeddings API](https://ai.google.dev/api/embeddings). The owner-confirmed unbilled Free configuration is the $0 condition, not application counters. Standalone Phase 0 probes that bypass this app remain outside its ledger.

## Cleanup and recovery

The owner explicitly approved [the retention policy](RETENTION_REVIEW.md). Migration 20261130033750 installs private `supportloop.cleanup_expired(integer)` and a five-minute Supabase Cron schedule. [Supabase Cron](https://supabase.com/docs/guides/cron) runs independently of the web worker. Paused databases cannot run jobs.

Each pass deletes up to 200 expired sessions or sessions at least seven days old; normal session expiry is 24 hours. FKs cascade through messages, snapshots, operations, runs, prompts, events, proposals, challenges and simulated receipts. Locked sessions are skipped until another pass. Separately, each pass deletes up to 200 expired identity challenges and cancels up to 200 expired pending proposals. Live-session committed proposals, receipts and operation/replay records are retained. Expiry ends action reconciliation access; it does not promise permanent receipt access. Application deletion does not claim to purge infrastructure backups or provider logs.

Minute counters older than a day and daily counters older than seven days are pruned. Only this job's completed cron history older than seven days is pruned, up to the batch bound. No outbound request occurs in the job. Execution is SECURITY INVOKER with an empty search path and browser/public execution revoked. The diagnostics Enabled state checks that the exact schedule is active; job success remains a separate operational check.

A startup task scans stale run leases, then repeats every 30 seconds. A lease older than 90 seconds becomes failed/interrupted with saved partial output and one terminal event. Lazy access recovery remains. Storage outages keep /health available and return fixed 503 messages from data/readiness routes. Recovery resumes when storage returns. This does not test Render's sleeping-service delay or restart a paused Supabase project.

Fetch/SSE resumes retained events with a cursor and rejects gaps/duplicates. At most three automatic reconnects use exponential backoff plus jitter; a manual reconnect preserves the original request ID. Uncertain confirmations reconcile their ledger record. No fresh action is submitted merely because its response was lost. HTTP 429 includes a Retry-After header and a wait message. Voice reconnect is explicit and does not replay old audio.

## Inspector and voice semantics

| Display | Meaning / origin |
| --- | --- |
| Provider first token | Provider stream start to first text delta on server; unavailable for extractive/tool runs |
| First saved answer | Run creation to start of first answer-persistence transaction; not commit acknowledgment or screen paint |
| First streamed display | First received delta in this browser connection; associated with that run; unavailable after reload without a stream measurement |
| Total run time | Server run creation to terminal transaction timestamp |
| Voice preparation | Local synthesis plus current evidence/lease revalidation boundary; server measured |
| Browser scheduled audio | Client-reported time to scheduling first PCM; not acoustic onset |
| Local queue clear | Client-reported duration of clearing scheduled playback; excludes speech detection and physical silence |
| Token usage | Provider-reported fields, otherwise unavailable |
| Cost | Dated hypothetical paid-rate comparison; no invoice or measured charge is asserted |

Sanitized historical prompts, exact source version/checksum/passage, retrieval ranking signals, release decision and tool provenance stay owner-scoped. They contain no private reasoning trace. A shared reservation summary explicitly exposes unknown historical batch sizes. Never reconstruct verification codes or hashes into diagnostics.

Only completed, current, authorized policy/tool text enters speech. Replies above 500 characters or 85 words produce a fixed notice to read the complete saved answer and sources; no legal condition is blindly truncated. Unmatched voice topics ask for repetition without a provider dispatch. Permission denial explains browser site settings. A late microphone grant releases the track after Stop; disconnect/mode/unmount clear tracks, worklet, sources, context, socket and timers. Obsolete synthesis failures cannot overwrite a newer turn. Correct in chat pre-fills the recognized transcript and refreshes canonical state before a versioned mode change. Nothing is submitted as an account action by speech alone.

## Reproduce checks

Start the API using README's command, then:

```sh
.venv/bin/python -m unittest discover -s apps/api/tests -v
.venv/bin/python scripts/phase-6/verify-retention.py
node scripts/phase-5/test-audio.mjs
node --experimental-vm-modules scripts/phase-6/test-voice-recovery.mjs
npm run schema
npm run lint
npm run format:check
```

Use Node 24, or prefix npm/node commands with `env PATH="$PWD/.local/runtime/node_modules/.bin:$PATH"`. Retention verification calls the approved cleanup function and expires/deletes its own synthetic test session. One branch rolls back fixtures after checking cascades; the other commits expiry deletion and verifies a 404. Do not run it against a project whose deletion policy has not been approved. Test messages, IDs and counters belong only to the test workflow. The migration runner verifies immutable applied SQL and does not reapply it.

Optional live checks spend existing free quota reservations:

```sh
.venv/bin/python scripts/phase-6/evaluate.py
.venv/bin/python scripts/phase-6/live-smoke.py
```

The first makes one batch with 25 synthetic/previously observed ASR strings. The second makes one model call and records safe replay/persistence/timing evidence, including batched delta receipts. Do not run live work concurrently with the admission suite, which intentionally fills the two-run limit. No raw microphone recording is needed. Browser QA's synthetic speech button requires process-local `ENABLE_DEMO_FAILURES=yes`; it is unavailable in production. Stop the local server with Ctrl-C after checks. The database cleanup schedule continues independently.
