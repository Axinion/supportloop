# SupportLoop architecture

SupportLoop serves a React/Vite/TypeScript client and FastAPI API from one origin. One Python worker owns live runs and one offline speech recognizer. Private Supabase Postgres stores durable state and pgvector evidence; Gemini Free supplies general text and query/document embeddings. Every identity, contract, invoice, refund and review is fictional.

```mermaid
flowchart TD
  UI[React client: chat, voice, inspector] -->|HttpOnly owner cookie + request ID| API[FastAPI: owner, origin, version and resource gates]
  UI -->|Epoch-tagged PCM / same-origin WebSocket| STT[Vosk: memory-only recognition]
  STT --> API
  API --> R{Current request route}
  R -->|General typed conversation| G[Gemini streaming: sanitized bounded prompt]
  R -->|Support policy| E[Hybrid pgvector + keyword retrieval]
  R -->|Fictional account request| T[Bounded identity, subscription, contract and policy tools]
  E --> V[Exact source/version/checksum, access and date verification]
  T --> V
  T -->|Exact visible confirmation| A[Atomic simulated action + unique ledger receipt]
  V --> DB[(Private Supabase: sessions, messages, runs, events, facts, proposals, receipts)]
  A --> DB
  G --> DB
  DB -->|Ordered durable SSE/replay events| UI
  V -->|Completed current authorized answer only| S[Local synthesis: eSpeak NG / development macOS voice]
  S -->|Epoch/run/sequence-tagged approved PCM| UI
  C[Supabase Cron: approved bounded expiry cleanup] --> DB
```

## Authority and persistence

- An opaque HttpOnly SameSite owner cookie authorizes server-owned sessions. Only its hash is persisted. Production requires HTTPS and Secure cookies. Session UUIDs alone grant no access.
- The private `supportloop` schema grants browser roles neither schema usage nor table/function access; RLS is enabled without exposing public policies. Every API read/mutation checks owner and expiry. The backend uses verified TLS to the Session pooler; no provider/database secret is bundled into JavaScript.
- A request UUID, generation and expected version bind mutations. Session/run locks serialize checks; exact proposals bind customer, invoice, integer amount/currency, expiry and generation. Committing the ledger, copied facts, saved reply and replay events is atomic. An uncertain response reconciles the existing operation/receipt. Stop cannot undo a committed action.
- Each session has an independent fictional snapshot. Reset affects that snapshot/generation and preserves prior committed receipts until session expiry. Context spans chat and voice. The fixture/policy clock is deliberately fixed at November 28, 2026, independently of wall-clock session/challenge expiry.

## Grounding boundary

The 24-section versioned JSON corpus is ingested with `gemini-embedding-001`, 768 dimensions. Publication validates the manifest, reuses unchanged checksums, and atomically replaces obsolete rows under an advisory lock. Retrieval filters visibility and effective/superseded versions before English-keyword/vector reciprocal-rank fusion. A narrow intent coverage gate chooses a supported source; top-eight and score/lexical gates remain heuristic, not calibrated confidence. Release checks exact canonical text, checksum, title, version, visibility and current fixture-date applicability. Low evidence/conflicts clarify or escalate. No raw generative policy prose enters speech.

Phase 7 improves timing, date-conflict, confirmation and timeout wording and blocks several unrelated subjects that share support keywords. It does not establish unrestricted semantic coverage. The 50-case result is a pre-labeled same-author development/challenge evaluation, not an independent benchmark. Account workflows and typed general conversation have separate integration checks.

## Speech and cancellation

Vosk small-en-us-0.15 recognizes bounded 16kHz mono PCM in memory. Only completed current approved policy/tool text enters synthesis, checked before and after preparation. Replies over 500 characters or 85 words use a fixed read-full-answer notice. Output PCM carries audio epoch, run UUID and sequence. Speech onset/Stop clears scheduled sources locally, advances the epoch, cancels obsolete work and rejects late writes. Mode exit/end/disconnect/unmount releases tracks, worklet, context, socket, queued sources and timers. Recognition and three-second acoustic latency targets remain unproven across devices; the existing samples are slower and include misrecognition.

## Operational limits and diagnostics

The [Phase 6 contract](phase-6/RESILIENCE.md) specifies combined <=100 daily provider reservations/six per minute, separate embedding item counts, request/owner/network/voice/session/run/body limits and seven-day maximum retention. Normal session/cookie expiry is 24 hours. The explicitly approved five-minute Cron job deletes expired associated records; live receipts/replay remain until expiry. Startup/30-second stale-lease recovery, sanitized 503s, bounded stream reconnect and idempotent action reconciliation handle outages. Voice cleanup sends an explicit End control before transport closure so proxy close propagation does not retain the singleton voice slot. The server still awaits owned work cleanup before releasing it; a new connection gets a fresh lease and never replays old audio.

The inspector exposes sanitized historical prompt snapshots, evidence and tool provenance, provider-reported usage and clearly scoped timing fields. Browser scheduled playback is not acoustic onset; clearing queued sources excludes speech-detection delay. Missing values remain unavailable. [The dated rate table](phase-7/rates.json) describes the hypothetical paid-rate comparison. Account Free/no-billing controls, not application counters, establish the $0 condition.

## Deployment boundary

The Dockerfile builds the frontend, installs one Linux Python worker, checksum-verified offline model and eSpeak NG, then serves built assets/API together. A container-local speech check now fails the build if Linux assets/synthesis fail. The actual Render Linux build passed Vosk/eSpeak checks (initial peak build-check RSS 191.8 MiB; corrected build 189.5 MiB). The public Free service is live at https://supportloop-d4d1.onrender.com, with real HTTPS/SSE/WSS checks and owner-reported physical voice acceptance. This Mac still has no local container runtime. Build RSS and one-voice HTTP responsiveness do not establish sustained runtime capacity; CPU/RAM charts are unavailable on Render Free. Static Sites hosting cannot run this Python/Vosk server or its TCP pooler connection, so it is not a compatible deployment substitute. See [deployment instructions](phase-7/DEPLOYMENT.md).
