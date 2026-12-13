# SupportLoop

A customer support assistant for fictional software company LoopDesk, with streaming chat, cited policy answers, guarded account workflows, and interruptible voice.

**[Live demo](https://supportloop-d4d1.onrender.com)**

The flagship UI and human-handoff upgrade is local and has **not been deployed**. [Phase status and verification](docs/flagship/STATUS.md).

## Try the offline workspace

With Node 24.11.1, run `npm ci` then `npm run dev` and open [the fixture workspace](http://127.0.0.1:5173/?mode=fixture). No Python server, Gemini key, database or speech model is needed for this mode.

Explore six synthetic customer scenarios, public policy citations, authored account-workflow examples, local practice replies, responsive navigation and light/dark/system themes. Fixture replies are deterministic examples, not AI inference or live retrieval. No identity is verified, ticket created, refund executed, audio captured or server message persisted. Practice messages reset on reload. Theme preferences remain on this device.

The existing customer route `/` and `/?mode=live` use the configured API. Enter live mode deliberately through Settings; fixture data is never submitted to it. Live history indexes at most 24 sessions actually created/loaded in this browser, stores scenario metadata rather than transcripts, and reauthorizes every reopen on the server. Expired metadata is pruned when read and periodically while the live UI is open; browser preferences are not server records. Phase 02 now passes all 88 Python tests against an isolated local database, plus digital speech and real local handoff browser tests. Physical microphone/acoustic acceptance and sustained hosted capacity remain unmeasured.

## Try simulated human handoff locally

With the isolated local prerequisites in the [integration guide](docs/flagship/local-integration.md), open [the model-disabled local workspace](http://127.0.0.1:48240/). Request a human handoff, choose a disputed-refund or unknown-documentation example, and explicitly enter the simulated agent role. Inbox supports assignment, takeover, public human replies, private notes, resolution, customer feedback and reopening. One current case belongs to one session; no real support team is contacted. Agent URLs alone grant no access.

[Phase 02 results](docs/flagship/phase-02.md) include role/privacy/concurrency tests and screenshots. The new migration is applied only to the disposable local cluster. Phase 03 is complete locally with 107 passing Python tests, 50 browser assertions, 15 screenshots and a passing build; Phase 04 now adds the offline Evaluation Lab and awaits owner review. See the [low-memory workflow](docs/flagship/low-memory.md).

## Traces checkpoint and RAM limits

The local Phase 03 candidate adds scoped read-only run recordings, monotonic timing, bounded playback and sanitized summary export. It has not been deployed. [Phase 03 evidence and browser review](docs/flagship/phase-03.md).

On the 8 GB Mac, use [serial guarded commands](docs/flagship/low-memory.md), with one worker and a bounded Node heap. They stop jobs at the memory/headroom floor and clean up test services. Do not leave the database/API/browser preview running after verification or run browser suites in parallel. Browser review now passes under the owner-approved moderate profile, with about 816 MiB sampled project RSS; the conservative default remains available. These are scoped tests, not general capacity guarantees.

## Evaluation Lab (local, read-only)

Open `/?workspace=evaluation` on the built app, or choose **Evaluation** in navigation. This lazy-loaded view reads a compact local experiment artifact; it needs no API, database, model or microphone. It supports method/split comparison, case filters, expected/actual source ranks, metric definitions and JSON/CSV downloads.

The first benchmark has 96 synthetic cases in 31 frozen families. Keyword, TF-IDF and RRF each matched decision/evidence labels on **16/24 held-out cases**; no held-out improvement is claimed. The lexical-vector controls are not Gemini embeddings. Human review is pending. [Dataset card](docs/flagship/evaluation/DATASET_CARD.md) · [Research report](docs/flagship/evaluation/RESEARCH_REPORT.md) · [Phase 04 checks and RAM evidence](docs/flagship/phase-04.md).

Phase 04 passes 124 Python tests and 41 targeted browser assertions. Jobs run serially; all task-owned test services are stopped afterward. No permanent preview, new dependency, deployment or billing change was introduced. Use the [guarded workflow](docs/flagship/low-memory.md); a sampled RSS measurement is not a capacity/FPS guarantee.

## Features

- Streaming chat with saved conversations, reconnect, Stop, and Retry.
- Policy answers with versioned citations and access checks.
- Multi-step account tools with demo verification, explicit confirmation, and idempotent simulated receipts.
- Voice with interruption handling and shared chat history.
- Inspect panel for tool steps, response timing, and token usage.

All accounts and actions are fictional. No real refunds or external support messages are sent.

## Architecture

React/TypeScript and FastAPI share one origin for chat (SSE), voice (WebSocket), and session cookies. Private Supabase Postgres stores sessions, events, policy vectors, and action receipts. Gemini handles general chat and embeddings; Vosk and eSpeak NG provide speech on the hosted Linux service.

**RAG:** 24 authored policy-section chunks preserve conditions and exceptions without sliding-window overlap. Each carries version, visibility, and precedence metadata. Retrieval combines 768-dimensional vectors with keyword search; the backend revalidates canonical passages and permissions before releasing cited answers.

**Guardrails:** The server owns identity, tier access, tool prerequisites, and action authorization. Account actions require an exact, unexpired confirmation and use idempotent receipts. Secrets stay server-side; raw microphone audio is not stored.

**Trade-offs:** Exact policy passages and bounded tool workflows favor auditability over flexible model planning. Offline speech avoids paid speech services but has recognition limits. A single Free Render service keeps deployment simple, with cold-start and capacity constraints.

[Architecture details](docs/ARCHITECTURE.md)

## Local setup

Requires Node **24.11.1**, Python **3.11**, and Supabase/Gemini projects with available free quota.

```sh
npm ci
python3 -m venv .venv
.venv/bin/pip install -r apps/api/requirements-dev.txt
cp -n .env.example .env
```

Set `DATABASE_URL` to the Supabase Session pooler URI, keep the supplied `PGSSLROOTCERT` path, and add `GEMINI_API_KEY`. Set `GEMINI_FREE_CONFIRMED=yes` after verifying the key belongs to an unbilled project. Keep `.env` private.

```sh
.venv/bin/python scripts/phase-1/migrate.py
.venv/bin/python scripts/phase-3/ingest.py
.venv/bin/python scripts/phase-5/install-model.py
npm run build
.venv/bin/python -m uvicorn supportloop.main:app --app-dir apps/api --host 127.0.0.1 --port 48240 --ws websockets --ws-max-size 4096 --ws-max-queue 16 --no-proxy-headers --no-access-log
```

Open [localhost:48240](http://127.0.0.1:48240). For frontend development, run `npm run dev` alongside the API. Linux voice requires eSpeak NG; the Docker image installs it.

## Checks

```sh
npm run lint
npm run format:check
# Requires the local API and configured demo database:
.venv/bin/python -m unittest discover -s apps/api/tests -v
```

Offline and browser checks (build before browser checks; installed Chrome or `BASELINE_CHROME` required):

```sh
.venv/bin/python scripts/flagship/check-baseline.py
.venv/bin/python scripts/flagship/check-ui-contracts.py
node --experimental-vm-modules scripts/flagship/test-history.mjs
node scripts/flagship/phase-01-smoke.mjs
node scripts/flagship/phase-01-live-client.mjs
# Actual local API + disposable database, build frozen and API already running:
node scripts/flagship/phase-02-browser.mjs
```

The Phase 01 browser suites use fixtures or an independent synthetic HTTP/SSE stub. Phase 02 adds a real local API/database journey; the Python suite covers authorization and atomicity. None of these establish provider quality or physical voice. Run mutating integration tests only against a disposable migrated/seeded database, never the shared live demo. [Phase 02 report](docs/flagship/phase-02.md) separates evidence and limitations.

## Deployment

`Dockerfile` builds the frontend and serves it with FastAPI. `render.yaml` configures one Free web service. Add database and Gemini credentials as server secrets; use `/health` for health checks and `/ready` for dependency readiness.

[Deployment guide](docs/phase-7/DEPLOYMENT.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

## Selective uncertainty checkpoint

The Evaluation Lab includes an offline shadow risk/coverage assessment and export. No calibration threshold qualified, so the runtime heuristic remains active. No calibrated confidence percentages are shown; human label review and fresh held-out validation remain pending. [Phase 05 results](docs/flagship/phase-05.md): 133 Python tests and 44 browser assertions pass, with serial RAM-guarded checks and cleanup.

## Digital Twin checkpoint

The Evaluation Lab now includes recorded scenario/repetition selection, expected/observed state, sanitized HTTP-step playback and export. Sixteen scripted families passed 48 controlled executions through real orchestration and isolated persistence; this is not live-model or independent pass^k evidence. [Phase 06](docs/flagship/phase-06.md) records limits, RAM safeguards and reproducible commands. No playback executes tools or a model.

## Knowledge gap checkpoint

The Evaluation Lab adds a synthetic gap queue with public-source comparison, local review history, merge/dismiss/address controls and versioned article-proposal export. Nothing is published. Real human policy review and candidate-specific evaluation remain pending. [Phase 07](docs/flagship/phase-07.md) reports all metrics and limitations: 144 Python tests and 55 browser checks pass; no model or new hosted service is needed.

## Incident intelligence checkpoint

The Evaluation Lab includes a seeded incident queue, observed/baseline rate timeline and local triage → simulated verification → explicit approval → feature/time-bound support response preview. Nothing is published or integrated into live conversations. [Phase 08](docs/flagship/phase-08.md) documents synthetic assumptions, remaining semantic/integration gaps, 152 passing Python tests and 66 browser checks. Runs remain serial and memory-guarded.
