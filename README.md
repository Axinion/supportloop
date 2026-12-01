# SupportLoop

A customer support assistant demo for fictional software company LoopDesk.

React/TypeScript provides streaming chat, cited policies, inspectable tool execution and interruptible voice. A single FastAPI service uses private Supabase Postgres for durable sessions, events, account fixtures and simulated receipts. General chat uses Gemini; support policy and action decisions pass backend evidence and authorization gates. Voice uses hosted Vosk and eSpeak with shared chat memory.

## Submission deliverables

[Submission packet and final checklist](SUBMISSION.md).

| Deliverable | Link/status |
| --- | --- |
| Full source and environment example | [Private GitHub repository](https://github.com/Axinion/supportloop), [.env.example](.env.example) |
| Working deployed demo | [Open SupportLoop](https://supportloop-d4d1.onrender.com) |
| 5–8 minute screen + webcam Loom | Recording pending; [timed narration and screen actions](docs/phase-7/LOOM_SCRIPT.md) are ready. Replace this status with the actual viewable recording link before submission. |

The repository is private. Grant the intended evaluator access before submitting; a repository URL alone does not grant access.

## Architecture and chunking choices

The React client and FastAPI API share one origin for cookies, SSE and WSS. The server owns identity checks, session versions, evidence access and action authorization. Postgres is the source of truth across reload, reconnect and process restart. [Architecture diagram and details](docs/ARCHITECTURE.md).

The curated corpus has **24 semantic policy-section chunks**, each **10–1,600 characters**. Boundaries follow authored clauses, preserving conditions and exceptions together. Each chunk carries an ID, title, section, version, tier, effective dates and precedence. There is no automatic sliding-window overlap. Embeddings combine title, section, keywords and text using **768 dimensions**. Ingestion validates the complete manifest, reuses unchanged checksums and atomically replaces obsolete records.

Retrieval applies visibility/effective-version filters before vector/English-keyword reciprocal-rank fusion. A narrow topic router and top-eight/score gates select candidates; scores are heuristic. Release revalidates the exact canonical passage and checksum. Unsupported requests clarify or escalate. This is designed for a small authored policy corpus, not general PDF ingestion.

## Key trade-offs

- **Grounding:** exact canonical passages give inspectable citations and preserve conditions; wording is less conversational than generated policy summaries.
- **Tools:** a bounded adaptive state machine enforces prerequisites, exact confirmation and idempotent receipts; it is less flexible than unrestricted model-planned actions.
- **Voice:** offline Vosk/eSpeak avoids a paid speech dependency; the small English recognizer can mishear speech, and one recognizer limits concurrency.
- **Hosting:** one Free Docker service simplifies transport and deployment; free allowances, possible sleep and limited resource observability constrain reliability/capacity claims.
- **Persistence:** private Postgres stores canonical state and replay; database round trips add latency. Anonymous sessions expire normally after 24 hours, with owner-approved bounded cleanup and a seven-day maximum.

## Delivery status · November 30, 2026

The deployed Phase 7 prototype is ready for review. The 50-case public retrieval/release set passed **50/50**, compared with **38/50** before the routing changes. It is a same-author pre-labeled development/challenge set, not a blind accuracy benchmark. The final **73 Python regression cases** passed; **two earlier retention integrations** are retained separately. The six real-HTTP walkthroughs and a two-turn digital voice/interruption smoke passed. One real text retry timed out; a second manual retry completed without duplicating the question. Voice latency and recognition limitations remain documented.

**Public demo:** [Open SupportLoop](https://supportloop-d4d1.onrender.com). One Render Free Docker service is live, backed by the existing Supabase and unbilled Gemini projects. Hosted checks passed six workflows, eight session tests, real Gemini SSE/replay, exact-run Stop, production cookie/origin guards, and two digital WSS voice turns with interruption. The hosted voice samples measured 1.348 and 1.843 seconds from final transcript to first PCM; this is not an acoustic latency guarantee. The owner reported successful hosted microphone/interruption/reconnect. The automated rapid-reconnect rejection was fixed with explicit End and verified at 1.811 seconds; original failures are retained; a 16-minute quiet interval measured 725 ms to readiness and 137 ms warm, but actual platform spin-down/cold wake was not confirmed. See [hosted acceptance](docs/phase-7/HOSTED_ACCEPTANCE.md).

- [Current report and limits](docs/phase-7/REPORT.md)
- [Requirements mapped to evidence](docs/phase-7/REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Six-step walkthrough](docs/phase-7/WALKTHROUGH.md)
- [Deployment and hosting limits](docs/phase-7/DEPLOYMENT.md)

## Local setup

Use Node **24.11.1** (also specified in `.nvmrc`) and Python **3.11**.

```sh
npm ci
python3 -m venv .venv
.venv/bin/pip install -r apps/api/requirements-dev.txt
cp -n .env.example .env
```

The current workspace already has its environment and virtual environment. Keep `.env` private. Required server settings are `DATABASE_URL` with the Supabase Session pooler URI and `PGSSLROOTCERT` pointing to `scripts/phase-0/supabase-prod-ca-2021.crt`. The example uses a relative path, while the prepared local environment uses an absolute path. Live chat also needs GEMINI_API_KEY and GEMINI_FREE_CONFIRMED=yes for an owner-verified unbilled Free project. The text model is pinned to gemini-3.1-flash-lite. These settings are already prepared in this workspace.

Apply migrations, build and launch:

```sh
.venv/bin/python scripts/phase-1/migrate.py
npm run build
.venv/bin/python -m uvicorn supportloop.main:app --app-dir apps/api --host 127.0.0.1 --port 48240 --no-proxy-headers --no-access-log
```

Open [the local workspace](http://127.0.0.1:48240). Ctrl-C stops the server. For live frontend editing, keep the API running and run `npm run dev` in another terminal. Vite opens on port 5173 and proxies `/api` to the local backend.

This Mac also has an ignored Node 24 binary under `.local/runtime/node_modules/.bin`. If your terminal still selects Node 26, use:

```sh
PATH="$PWD/.local/runtime/node_modules/.bin:$PATH" npm run build
```

## Checks

```sh
npm run schema
npm run lint
npm run format:check
# Run with the API running, using the same demo DATABASE_URL:
.venv/bin/python -m unittest discover -s apps/api/tests -v
```

The acceptance suite creates fictional sessions, exercises the live database, then deletes only its own test sessions. The streaming tests use a controlled provider, and the original session tests use the running local API. It checks owner isolation, missing credentials, committed reload, concurrent request retries, version conflicts, reset replay, scenario replacement, cross-mode memory, expiry, source visibility and request-origin controls. The automated suites make no LLM requests. A separate live smoke script is described below.

`npm run schema` exports Pydantic/OpenAPI definitions and generates the frontend types in `packages/shared/api.d.ts`. Extend the discriminated RunEvent union before adding new streaming event families.

Migrations live in `db/migrations`. Their filenames were created with the Supabase CLI. The migration script takes a transaction lock, verifies already-applied SQL against the Supabase ledger by version or name, and applies missing migrations transactionally. Do not edit applied SQL. Add a new migration for a schema change.

## Session behavior

- The server stores a hash of an opaque owner cookie. Session IDs identify records and the cookie authorizes access.
- Cookies are HttpOnly and SameSite=Lax. Production cookies also use Secure. Anonymous sessions and cookies expire after 24 hours.
- Every mutation has a UUID request ID and expected session version. Retrying the same input preserves the original outcome. Reusing an ID for different input returns a conflict.
- A row lock serializes changes. Reset and mode changes increment the version, and reset advances the generation. Replaying an old reset preserves messages saved afterward.
- Scenario facts are copied into a private per-session snapshot. Browser responses contain public fictional scenario summaries. Identity checks and access to account facts arrive in the tool phase.
- The application schema is private. Browser database roles have no privileges and RLS is enabled without public policies. The backend performs owner checks on every session route.
- The legacy save endpoint permits 20 messages. Streaming permits 20 user questions per session. Both share a 200-operation limit and at most 12 active sessions per owner cookie. Phase 2 adds a two-run global admission limit and a durable provider-dispatch budget. Phase 6 adds HTTP/owner/network limits and a 100-session global admission cap. See [the operating contract](docs/phase-6/RESILIENCE.md).
- Expired sessions are inaccessible. The explicitly approved Supabase Cron job removes expired sessions and associated records every five minutes in bounded batches, with a seven-day maximum. Live-session receipts and replay records remain available until session expiry.
- The diagnostics drawer shows actual session version and browser request duration. Live runs additionally expose provider timing and reported token usage, browser first-display latency, sanitized prompts and a dated paid-rate comparison. Metrics stay unavailable when the provider did not report them.

The database credential is privileged and stays on the server. Browser code receives no database credentials, provider keys or owner-cookie values. Microphone audio is processed in memory and is not stored. Use fictional data throughout.

## Render deployment

`Dockerfile` builds React with Node 24 and serves it with FastAPI in one Python container. `render.yaml` declares a single **Free** web service. This keeps frontend and API on the same origin.

This workspace is connected to the private source repository Axinion/supportloop. The Free Docker service is live; its deployed source commit and measured checks are recorded in docs/phase-7/hosted/run-1/deployment.json. In a **Free/Hobby workspace with no payment method**, connect the source repository and use the Blueprint, or create a Docker web service using the root Dockerfile and Free instance plan.

Set `DATABASE_URL` as a server secret in Render. The image contains the public CA and the backend selects its bundled path automatically. Leave the Mac-specific `PGSSLROOTCERT` value out of the hosted environment. `APP_ENV=production` is supplied by the image and Blueprint. Render supplies `RENDER_EXTERNAL_URL`, which establishes the allowed browser origin. If using a custom host later, set `APP_ORIGIN` to that exact HTTPS origin.

Apply migrations from the prepared local workspace before deploying. Health check is `/health`; dependency readiness is `/ready`. Start uses Render's supplied `PORT` and one worker. Live chat requires server-only GEMINI_API_KEY and GEMINI_FREE_CONFIRMED=yes after checking the project remains unbilled. Failure controls are always disabled in production.

After deployment, confirm a Secure/HttpOnly owner cookie, save/reload and reset in two isolated browser profiles, verify cross-session 404 responses, and repeat the transport probes once those routes are integrated. Record cold starts separately from warm latency. Current local results do not establish hosted acceptance.

No Docker runtime is installed on the development Mac, so the image build and hosted runtime require verification. Render account limits, no-card status and remaining free allowances must be checked before publishing.


## Streaming chat

POST `/api/sessions/:id/runs` accepts a question, request UUID and expected version and returns fetch-based SSE. The reservation, user message and retry ledger commit before provider dispatch. A process task generates independently of the reader, so disconnecting the browser preserves the run. GET `/api/runs/:id/events?after=N` replays ordered retained events. The frontend drops duplicate sequences, rejects gaps, reconnects up to three times, and offers a manual reconnect after that.

POST `/api/runs/:id/cancel` stops a run and atomically preserves its released partial answer. POST `/api/runs/:id/retry` retries the latest failed or cancelled answer using the same user message. Both require owner access. Cancel accepts the last observed version and targets only that run. Retry requires the current session version. A new retry request creates a new run; replaying that request reuses the same run. An older failed run with a later answer returns a conflict.

Reset and mode changes cancel the active run before modifying the session. Run version, mode and generation checks reject obsolete callbacks. A process failure leaves a lease that is classified as interrupted when the run is accessed after 90 seconds, or the next reservation scans for stale runs. Phase 6 also reconciles at startup and every 30 seconds.

The model context contains at most 12 recent complete messages/user questions, with at most 2,000 characters per message. Partial assistant output is retained in the conversation but excluded from the next provider context. Provider output is capped at 512 tokens and 4,000 characters; generation is bounded to 40 seconds. At most two runs can be active globally and one per session. A durable application counter allows at most 100 combined text/embedding dispatch reservations per Pacific quota day, with six per minute, configurable downward with `MODEL_REQUESTS_PER_DAY`. Manual probes outside the app are outside this counter. Provider account controls establish the $0 condition.

Public support questions use hybrid pgvector/English keyword retrieval over `knowledge/policies.json`. Policy answers quote exact validated passages with versioned citation buttons. General questions retain Gemini streaming. Restricted sources require trusted demo verification and the backend-derived tier. Policy delivery uses the fixture clock 2026-11-28, checks current versions and public access before release, and clarifies unsupported requests. It makes no text-model request; embeddings now share the text allowance of at most 100 outbound dispatch reservations/day. Known batch item counts are recorded separately; historical batch sizes remain unknown.

After migrations, ingest the corpus before using policy chat:

```sh
.venv/bin/python scripts/phase-3/ingest.py
```

The full manifest is validated before embeddings. Changed checksums are embedded at 768 dimensions using gemini-embedding-001. Publication atomically replaces obsolete chunks. An unchanged repeat reuses stored vectors. The curated live retrieval check makes one batch of 16 synthetic query embeddings:

```sh
.venv/bin/python scripts/phase-3/evaluate.py
```

See `docs/phase-3/evaluation.json` for results and the Phase 3 report for the narrow intent router, heuristic retrieval gates, access restrictions and evaluation limits.

To enable development-only timeout/rate-limit controls for one request:

```sh
ENABLE_DEMO_FAILURES=yes .venv/bin/python -m uvicorn supportloop.main:app --app-dir apps/api --host 127.0.0.1 --port 48240 --no-proxy-headers --no-access-log
```

Select the failure above the composer, send a fictional message, then use **Retry answer**. The injected failure makes no provider call, and a retry uses the normal model path.

The real smoke test makes one authorized Gemini request, closes the reader after two deltas, reconnects, verifies a contiguous replay and saved answer, and deletes its own session. The application usage reservation is retained.

```sh
.venv/bin/python scripts/phase-2/live-smoke.py
```

Run it only with an unbilled project and available free quota. The paid-rate comparison uses $0.25/M input and $1.50/M output, including thinking when total-token metadata permits that calculation. Rates were checked November 29, 2026. [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing)

## Fictional account workflows

Select D01, ask to check the post-cancellation charge, then open the **demo verification card**. Enter its one-use fictional code in the dedicated field. Choose **Continue account check** to resume the original question. Review customer, invoice, amount, currency, expiry and proposal version, then explicitly choose **Confirm simulated refund**. D01 records USD29 on I01. Reload and repeated account questions preserve the original receipt without creating another action. No real money or external support message is sent.

D02 creates a contract review ticket; verified Starter D03 cannot read Pro instructions; D04 deliberately fails its challenge; D05 requests a cancellation reference and offers unresolved review; D06 demonstrates one failed read and bounded retry. Inspector shows actual recorded tool steps. Source reads and retrieval use the same verified-tier permissions. General chat remains model streaming, while account decisions use deterministic guarded tools and exact canonical policy evidence.

POST `/api/sessions/:id/challenge` issues a five-minute one-use card. POST `/verify` accepts its challenge ID and code. Codes bypass chat and traces. POST `/reference` accepts the unresolved acknowledgement. The latest VERIFY_REQUIRED/NEEDS_REFERENCE run can resume through `/api/runs/:id/retry` without another user message. POST `/api/sessions/:id/confirm` accepts the complete exact Proposal and returns durable SSE replay of the atomic commit. Mutations require the owner cookie, request ID and expected version.

A new run or reset invalidates a pending proposal. A mode change preserves a still-valid exact proposal and rebinds its explicit confirmation to the current mode/version; changed facts or evidence cancel it. Confirmation rechecks the current mode/version, five-minute expiry, verified state, facts and policy checksums. A committed simulated action survives Stop and is reconciled through the ledger. Reset creates a fresh scenario generation, so its current action list is empty and previous-generation ledger records remain private until cleanup.

With ENABLE_DEMO_FAILURES=yes outside production, StartRun accepts tool_failure=persistent_timeout or rate_limit. ConfirmAction accepts failure_mode=lost_response to simulate 503 after commit; repeating the same request returns the original receipt. These extra failure controls are API-only. The D06 first-read failure is available through its normal scenario in the UI.

All account data and challenge cards are fictional. Demo verification is not production authentication. Tool selection uses a bounded state machine; model prose cannot authorize an action. [Phase 5 continuation](docs/phase-4/PHASE_5_PROMPT.md).

## Live voice

Voice focuses on verified LoopDesk support and uses the same saved conversation, tier checks, proposals and receipts as chat. Unmatched speech asks for a repeat without a model request. General-purpose questions remain available in typed chat. Only released evidence/tool text can enter synthesis; long replies use a fixed notice to read the complete saved answer and sources. All final recognized transcripts are saved; raw microphone audio is not stored.

Prepare the offline English model and launch one worker:

```sh
.venv/bin/pip install -r apps/api/requirements-dev.txt
.venv/bin/python scripts/phase-5/install-model.py
npm run build
.venv/bin/python -m uvicorn supportloop.main:app --app-dir apps/api --host 127.0.0.1 --port 48240 --ws websockets --ws-max-size 4096 --ws-max-queue 16 --no-proxy-headers --no-access-log
```

The prepared Mac already has the dependencies and a persistent model copy. It uses the built-in local voice; the Linux Docker image prepares Vosk and eSpeak NG. No speech API key or billing activation is required. The real Linux image and digital WSS speech passed; capacity evidence is limited to one voice connection with responsive HTTP. Runtime CPU/RAM charts require a paid Render plan and were not enabled.

Open the workspace, choose Voice and Start microphone, then allow microphone access. Use headphones and fictional details. Say “What is the refund window?” and wait for the spoken answer, then interrupt with “What about the cancellation reference?” End voice and switch to Chat to inspect the saved turns. Replies can take several seconds; the measured local sample was about ten seconds from final transcript receipt to first PCM. The small US-English recognizer may mishear speech and require repeats; Correct in chat pre-fills the recognized transcript for editing.

Connections last up to one minute. End voice releases the microphone and queued playback. Reconnect starts fresh capture using saved context and does not replay old audio. The visible exact confirmation button remains required in either mode. A valid pending proposal survives mode changes with a fresh current-version confirmation boundary; expiry or changed facts/evidence still invalidate it.

With development controls enabled, Test with synthetic speech exercises the same worklet/socket/recognizer without a physical microphone. It is not a device acceptance test. The standalone digital smoke makes two free query embeddings, stores two synthetic voice turns and cleans up only its own session:

```sh
.venv/bin/python scripts/phase-5/live-smoke.py
PATH="$PWD/.local/runtime/node_modules/.bin:$PATH" node scripts/phase-5/test-audio.mjs
```

[Voice protocol](docs/phase-5/PROTOCOL.md) documents frame formats, bounds and stale-event rejection. [Phase 5 report](docs/phase-5/REPORT.md) separates synthetic, user-reported, local and unverified hosted results. [Phase 6 continuation](docs/phase-5/PHASE_6_PROMPT.md).


## Phase 6 resilience checks

The [operating contract](docs/phase-6/RESILIENCE.md) specifies admission bounds, cleanup, measured timing boundaries and commands. After starting the API, rerun the Python suite and the focused checks:

```sh
.venv/bin/python scripts/phase-6/verify-retention.py
node scripts/phase-5/test-audio.mjs
node --experimental-vm-modules scripts/phase-6/test-voice-recovery.mjs
```

The owner approved permanent recurring retention on November 29, 2026. The retention verifier deliberately expires/deletes only its own synthetic session; another branch checks cascades in a rolled-back transaction. Supabase Cron continues after the local API stops. A paused database cannot execute its schedule. Current ASR and narrow paraphrase coverage remain limited; see the Phase 6 report's unchanged evaluation misses. No new manual credentials or paid service are required. Phase 7 now has a public Free deployment and actual HTTPS/WSS checks; see the current hosted acceptance report for remaining measurement limits.


## Phase 7 reproducibility and source package

The checked-in 50 query vectors are recorded synthetic evaluation inputs, not model weights. Reproduce the current public policy result without a new provider request (the private demo database must be reachable):

```sh
.venv/bin/python scripts/phase-7/evaluate.py --label current --output-directory .local/phase7/new-check
```

The helper refuses to overwrite prior evidence before opening a connection. Original before/after results and labels remain in `docs/phase-7`; the current replay uses the exact recorded vectors. Account orchestration and physical speech quality are separate from that score. Normal application retrieval still embeds a new question using the configured Free key.

With the API running, the focused real-HTTP and digital checks are:

```sh
.venv/bin/python scripts/phase-7/walkthrough.py
.venv/bin/python scripts/phase-7/voice-smoke.py
.venv/bin/python scripts/phase-7/check-http.py
.venv/bin/python scripts/phase-7/status.py
```

Walkthrough/voice checks create and clean up only their own fictional sessions; they can consume existing Free embedding reservations. `TEST_BASE_URL` selects the intended verified deployment for walkthrough/voice checks. For HTTPS, also set `TEST_OUTPUT_DIRECTORY` to a new evidence directory; existing evidence cannot be overwritten and the walkthrough uses normal confirmation/replay with production failure controls disabled. Read the hosted acceptance gate first. Keep provider-backed probes separate from the admission suite that intentionally fills the two-run ceiling.

Build the reviewed source ZIP without publishing or including private runtime files:

```sh
.venv/bin/python scripts/phase-7/package-source.py
```

This produces `artifacts/supportloop-source.zip` and its checksum manifest. Private `.env`, `.local`, installed packages/models, caches, output artifacts and Git metadata are excluded, and known live credential values are checked without logging them. Use the secret environment mechanism for hosting. See [third-party notices](THIRD_PARTY_NOTICES.md); the DM Sans license accompanies served fonts under `/assets/DM-Sans-OFL.txt`.

For a separate local outage screen, `scripts/phase-7/preview-outage.py` serves port 48241 against a deliberately unreachable loopback database. It does not modify `.env` or contact real Supabase. Stop it with Ctrl-C after QA; it is never a production launch command.
