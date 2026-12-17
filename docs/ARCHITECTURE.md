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

## Flagship Phase 02: isolated simulated human support

The local flagship candidate adds a session-scoped handoff workflow; it has not been deployed. `supportloop.tickets`, `ticket_audit`, `ticket_notes` and `agent_access` are private RLS tables. Tickets, internal notes and role access expire through the original session cascade. Each session generation has at most one case; no global operational inbox exists.

The customer's owner cookie remains required for all reads and writes. Explicit acceptance of the fictional demo-agent role issues an additional opaque HttpOnly cookie, stored only as a hash and bound to owner, session, generation and expiry. Workspace URLs confer no authority. Reset revokes agent access, and generation checks reject stale grant replay. This capability is a public-demo isolation mechanism, not production staff authentication.

Customer and agent responses use different models. Internal notes never enter public session messages, customer ticket/history, run traces, LLM context or speech. Human replies enter the existing canonical message table with explicit attribution. All new text is redacted; no model reasoning or credentials are stored in the handoff summary. Source retrieval still uses the customer's original verified permissions.

Ticket commands lock session → ticket → run and require both expected versions. The existing operation ledger hashes semantic request content and commits atomically with replies/notes/audit, so a lost response can be reconciled with the same request UUID. One active AI run remains the invariant. Takeover cancels it, invalidates pending proposals, rotates the voice epoch and sets `control_mode=human`; reservation/claim/persistence/workflow/confirmation/voice gates enforce that authority. Returning control or resolving starts no AI answer. Agent commands cannot execute account tools.

React retains the original chat and voice hooks. The agent UI is a separate route selected by `?workspace=agent&session=…`; the server independently authorizes it. Customer tracking uses public ticket state. The inbox filters the one current case, separates public reply and internal note composers, and requires human review of fixed editable suggestion templates. Visible-tab polling is five seconds and pauses around mutation/active customer transport. Offline `?mode=fixture` remains a separate read-only synthetic demonstration.

See [Phase 02 report](flagship/phase-02.md), [contracts](flagship/contracts.md), [migration](../db/migrations/20261210041130_flagship_handoff.sql) and [local integration](flagship/local-integration.md). The isolated local database has synthetic vectors; its tests do not establish model quality, acoustic latency or hosted capacity. Phase 03 implementation and its completed browser review are described below.

## Flagship Phase 03: execution recordings (local; ready for review)

Execution events now carry optional versioned trace/span metadata. The durable run UUID is the trace reference; deterministic span UUIDs identify root, steps and individual tool attempts. Private bounded clock state tracks monotonic starts within a process; incompatible/historical measurements stay unavailable. Existing wall-clock fields remain separately labeled. The original SSE envelope version/kinds and hook behavior are unchanged; token-delta events omit repeated stamps.

Three session-scoped GET routes use database-enforced read-only repeatable-read transactions. They independently check owner, expiry and current generation and never enter the engine's SSE recovery path. Only terminal recordings can be replayed/exported. Run pages cap at 50 and event pages at 100; keyset cursors use the scoped index. Summary exports and event views allowlist operational metadata, exclude raw prompts/text/private notes/errors and recheck canonical source references. Replay cannot change an action receipt or execute a model/tool, verified with execution sentinels and before/after DB snapshots.

`TraceExplorer` extends the inspector and powers session Traces navigation. It uses local page-bounded playback, basic semantic HTML/CSS distributions, and no new chart/collector dependency. Explicit offline reproduction creates fresh fixture state and a new labeled simulation UUID without copying private content. The UI passes 50 browser assertions and visual review with 15 captures; one page at a time and an explicit moderate memory profile keep review bounded. Earlier guard-stopped attempts remain historical evidence. Phase 04 follows below and awaits owner review.

[Phase 03](flagship/phase-03.md) records 107 passing Python tests, build/types/contracts/digital checks, controlled overhead measurements, migration rollback and the completed browser gate. [Low-memory workflow](flagship/low-memory.md) runs checks serially with bounded workers and automatic service cleanup. Sampled RSS/headroom limits are not guarantees of desktop FPS or hosted capacity. No new deployment or connected-resource mutation occurred.

## Flagship Phase 04: offline Evaluation Lab

The local Evaluation Lab at `/?workspace=evaluation` lazy-loads a bounded versioned public artifact and renders 12 cases / eight ranks at a time. It has no execution API or browser inference. Search/split/category/error controls, method comparison, source-rank drilldown, definitions, paired intervals and exports operate on the imported artifact. Historical same-author results are separate. Existing customer, agent, trace and voice paths remain unchanged.

The standard-library CLI evaluates 96 authored cases split by 31 scenario families, with frozen hashes/configuration and separate timing observations. Native keyword scoring uses the runtime's PostgreSQL English OR-query `ts_rank_cd`; a real DB test verifies lexical-score equivalence in read-only mode. Corpus-only sparse TF-IDF and fixed RRF provide explicit lexical controls. They do not reproduce real Gemini document embeddings or establish independent model accuracy. The local integration basis vectors are not scored by this comparison, and no provider or account tool executes.

No backend route/migration/dependency was added. All 27 Phase 03 runtime/schema files remain byte-identical. The public report includes only fictional case text, source IDs/versions/ranks and bounded metrics, excluding restricted passages, private notes and session data. Case/citation/abstention denominators and unavailable generated/action outcomes are explicit. Source/config/hash manifests, JSONL and aggregate JSON/CSV make results reproducible; timings remain separate. Human label review is pending. See [Phase 04](flagship/phase-04.md) and the [research report](flagship/evaluation/RESEARCH_REPORT.md).

## Flagship Phase 07: synthetic knowledge-gap review

A standard-library, bounded offline TF-IDF pipeline analyzes an allowlisted synthetic summary/reason dataset, separating missing evidence from retrieval/permission/outage/unsupported/conflict/outdated causes. Greedy single/complete-link controls, near-deduplication, stable membership hashes, singleton retention and explicit synthetic-window ranking produce compact public artifacts. No semantic embedding quality or independent human-label review is claimed.

The Lab presents public-source comparison and in-memory merge/dismiss/address/draft review. Draft edits and merges invalidate review. Versioned fixture proposals reference the baseline experiment but have no candidate evaluation and cannot publish. No operational traces/private notes are imported; no runtime API, database policy or corpus changes. See [Phase 07](flagship/phase-07.md) for measured comparison, limitations, verification and RAM cleanup.

## Flagship Phase 08: synthetic incident review

A standard-library seeded generator produces aggregate traffic and individual synthetic error tickets. Fixed count and rolling median/MAD rate detectors share warmup, volume, persistence and cooldown gates. Public versioned artifacts feed the existing Evaluation Lab with no new API, model, dependency or database schema. Grouping uses explicit feature taxonomy, not learned semantics.

Review is in-memory: triage → simulated verify → explicit public-notice approval. Feature/time relevance gates the agent/customer response preview; dismissal and merge revoke approval. No operational conversation, policy or ingestion changes. Release proximity is explicitly non-causal. Durable cross-workspace provenance and live notice integration remain pending. [Phase 08](flagship/phase-08.md) defines event metrics, assumptions, evidence and resource limits.

## Flagship Phase 09: bounded local release loop

A controlled owned API question now demonstrates missing-evidence ticket → scoped trace → proposed regression case, kept outside the frozen benchmark. The artifact’s link to the existing backup gap is an explicit fixture topic link, not a recomputed clustering result. The Lab exports the proposal and shows trace/ticket lineage without exposing a session ID or private notes.

The bounded release CLI validates the original corpus hash, fixed public document/version/effective date and gap/evaluation provenance. Its simulated approval binds exact candidate/evaluation hashes. It calls the existing advisory-lock atomic `publish`, verifies canonical evidence and tamper rejection, restores prior rows/vectors through the same function, checks snapshot equality and forces transaction rollback. It refuses all but the provider-disabled disposable loopback DB. This is an ingestion rehearsal, not a committed release or production publication; vectors are explicit synthetic basis vectors.

Browser state uses a strict size/schema/ID-allowlisted sessionStorage namespace. It can carry only fixed public notices and one candidate stage between the Lab and offline customer/agent context. Feature/time gates control notices; edits, merge/dismissal, rollback and reset invalidate applicable review. Browser storage remains untrusted and grants no server authority. The live customer/agent runtime does not read this store. Arbitrary edited drafts cannot be activated.

One exact Docker COPY addition includes the review artifact imported by the Lab; protected-contract checks pin this difference rather than waive the Dockerfile. All 27 Phase 03 runtime/schema assets, ten migrations and original dependency pins remain unchanged. CI is secret-free, manually dispatched and not yet executed remotely. Known framework advisories block external release; see [threat model](flagship/THREAT_MODEL.md), [reproducibility](flagship/REPRODUCIBILITY.md) and [Phase 09](flagship/phase-09.md).


## Phase 09 dependency compatibility follow-up

The tested security update uses FastAPI 0.140.0/Starlette 1.3.1/python-dotenv 1.2.4 and required annotated-doc 0.0.4. Build/local packaging tools are pinned separately and installed before application requirements. The existing fixed validation-error handler remains authoritative. A narrow `schema_compat` wrapper preserves the prior published ValidationError documentation by omitting new optional input/context fields; exact OpenAPI equality is verified. Contract guards pin the exact changes in dependencies, Docker bootstrapping and the main.py hook/new module; arbitrary drift still fails. No migration, API endpoint, citation/access/action policy or generated TypeScript change.

Current local Python/npm advisory audits report zero known findings and 165 Python tests / 10 real API browser checks pass. The original Phase09 dependency-blocker narrative above is historical. Full container/OS audit and deployment validation remain pending. [Follow-up evidence](flagship/phase-09-hardening.md).


## Phase 09 container-context and CI validation follow-up

Dockerfile’s public review artifact must survive `.dockerignore`; the original blanket docs exclusion prevented that COPY. Ordered parent exceptions now include only that JSON, excluding other docs/evidence and nested environment/local configuration paths. Exact ignore bytes are pinned in the existing contract guard. The new standard-library preflight checks actual disk context entries, current COPY inputs, exclusions and symlinks for a restricted syntax subset; BuildKit remains authoritative and has not run locally.

The manual Actions workflow now parses after fixing the unquoted pip colon-space scalar. It is gated to standard public Ubuntu runners; the optional Linux build/speech job runs after offline checks, pushes no image and uploads no cache/artifact. Runtime smoke is network-disabled, read-only, one CPU/384 MiB/90 seconds. Repository visibility, free-standard-public-runner policy and workflow registration were checked read-only. The prior branch and main failure records are retained; the main failure started no runner jobs. No new dispatch has occurred.

The [hash-bound owner review pack](flagship/review/PACK.md) keeps 16 authored research cases and two policy/notice decisions pending, with public excerpts only. Its provenance checker never grants runtime or deployment authority. No app/dependency/corpus/API change in this follow-up. See [validation report](flagship/phase-09-validation.md).
