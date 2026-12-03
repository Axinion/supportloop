# SupportLoop

A customer support assistant for fictional software company LoopDesk, with streaming chat, cited policy answers, guarded account workflows, and interruptible voice.

**[Live demo](https://supportloop-d4d1.onrender.com)**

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

## Deployment

`Dockerfile` builds the frontend and serves it with FastAPI. `render.yaml` configures one Free web service. Add database and Gemini credentials as server secrets; use `/health` for health checks and `/ready` for dependency readiness.

[Deployment guide](docs/phase-7/DEPLOYMENT.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)
