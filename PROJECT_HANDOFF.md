# Flagship development handoff

Updated December 16, 2026, America/Chicago. [Master roadmap](docs/flagship/ROADMAP.md), [status](docs/flagship/STATUS.md), [Phase 09](docs/flagship/phase-09.md) and [contracts](docs/flagship/contracts.md) govern the upgrade. Older publication permissions below are historical and do not authorize new pushes, deployment, billing or production mutations.

Checkout `/Users/mihirpandya/Documents/ChatGPT/Projects/SupportLoop`, branch `codex/phase-09-validation`, current HEAD `f6c0b89` (owner requested Phase 09/security commit/push). Remote main is now `5d20c2d` after PR#2 merge, with the same baseline tree. This validation follow-up is local/uncommitted; preserve earlier evidence. No private recovery settings were imported.

The owner approved the next phase and again emphasized limited RAM on the M2/8 GB Mac. The repository already had completed Phase 03, so this work implemented Phase 04. Keep jobs serial and low-priority with one worker and [the existing memory guard](docs/flagship/low-memory.md). Conservative defaults are unchanged. Previously approved moderate profile was used explicitly for builds/browser review; critical/unknown-pressure stops remain. Never kill user apps by name or leave a permanent preview running. All services started by this phase are stopped. An unrelated pre-existing server occupies 48240 and was left untouched; `SUPPORTLOOP_TEST_PORT=48241` makes the local test wrapper use a separate origin/log.

Phase 04 adds `/?workspace=evaluation`, a lazy-loaded read-only Lab using a bounded imported report. Method/split/category/error/search selection, 12-row case paging, expected/actual decisions/source ranks, metric denominators, paired intervals, history separation and JSON/CSV exports are functional. No API request/browser inference/model/action is needed. Restricted source passages and operational/private data are excluded. No new application dependency, migration, server route or runtime policy change was made; all 27 Phase 03 runtime/schema files remain byte-identical.

The standard-library CLI under `scripts/flagship/evaluation` freezes source/config protocol and scores 96 synthetic cases / 31 families: 48 development, 24 calibration, 24 held out. It compares native PostgreSQL keyword scoring, corpus-only sparse TF-IDF and fixed RRF lexical controls. The local integration basis vectors are not used as pretend Gemini embeddings. True semantic-hybrid quality remains unmeasured. Historical 50-case data/vectors/results remain unchanged. Human review of the [16-case pack](docs/flagship/evaluation/review-v1.json) is pending; no independent reviewer or agreement was invented.

Observed held-out decision/evidence result: **16/24 for each method**. RRF–keyword paired delta 0 pp; no held-out gain. Overall RRF 71/96 versus keyword 70/96 is only descriptive, with the extra success in development. The initial evaluator had a date/decision normalization defect; invalid output is preserved, positive-control coverage was added, and corrected/repeated holdout execution is disclosed. No labels/settings/runtime were tuned after observing test results. [Dataset card](docs/flagship/evaluation/DATASET_CARD.md) and [research report](docs/flagship/evaluation/RESEARCH_REPORT.md) define denominators and limitations. Model-generated accuracy, unsafe-action count, final-state task success and token usage are unavailable, not zero.

Passing final checks: **124 Python tests** (107 prior + 17 evaluation contracts, including real read-only SQL scorer equality), **41 Lab browser assertions / 11 fresh screenshots**, native and fixture byte-identical core reproduction, derived aggregate JSON/CSV/manifest equality, type-check/direct build, format/lint/contracts, five memory tests and existing Node audio/voice/API/history guards. Targeted browser review used one page/context and zero API/external requests; earlier full browser suites were not all rerun merely to repeat unchanged transports. The Lab check enters through the existing fixture customer UI. Evidence/source hashes are in the Phase 04 manifest.

Final sampled task RSS: experiment 112 MiB, full suite 248 MiB, types/build about 368 MiB, browser 753 MiB; largest across all attempts approximately 770 MiB. Conservative headroom stops/refusals remain recorded, not relabeled as passes. Measurements exclude compressed/graphics/user-app memory and are not hard limits or FPS/capacity guarantees. No heavy model or extra collector was added.

**Phase 05 was subsequently approved; see the update below.** Phase 04 implementation is ready for owner review, with human label review and real semantic evaluation explicitly pending. Do not infer approval of calibration/runtime changes or repeat a holdout and call it pristine. After review, use versioned labels, an eligible grounded-answer target, shadow-only uncertainty features and calibration-selected thresholds; retain heuristics if evidence is inadequate. Hard identity/access/citation/exact-confirmation gates remain mandatory.

## Phase 05 update

Current branch `codex/phase-05-uncertainty`. Offline shadow implementation and Lab assessment are ready for review; [report](docs/flagship/phase-05.md). Four outcomes and hard vetoes are tested; no runtime gate, API, dependency or migration changed. Fixed calibration-only grid found no qualifying cutoff (<=10% observed risk, >=3 answers), so threshold is null and release disabled. Sparse lexical features are not calibrated probabilities. Brier/ECE and fresh held-out model validation are unavailable; unreviewed Phase 04 labels and descriptive reuse of its test split are explicit. Reasons map to ticket categories but do not write operational tickets/traces. Do not claim live uncertainty integration or independent calibration.

All 133 Python tests and 44 current browser assertions pass; type/build/format/contracts pass. Reports reproduce byte-for-byte. Jobs remained serial; final full-suite/browser sampled 257/767 MiB; task-owned services closed. Existing runtime heuristics remain active. **Phase 06 was subsequently approved; see its update below.** No push, deployment, billing or live model execution occurred. Evidence is under docs/flagship/evidence/phase-05.

## Phase 06 update

December 13, 2026; branch `codex/phase-06-digital-twin`. [Phase 06](docs/flagship/phase-06.md) adds 16 versioned scripted families and 48 serial real-orchestration executions with controlled providers/isolated PostgreSQL, all passing. Existing acceptance drivers are reused explicitly; ambiguity and expired verification add two API journeys. Per-run driver assertions and SQL duplicate-refund counts verify real state. Three repetitions are fresh owned sessions, not independent stochastic trials or official pass^k. No live-model success claim.

The Evaluation Lab has a read-only Digital Twin selector, repetition comparison, expected/actual final state, bounded sanitized HTTP-step seek and export. Browser gate passes 48 assertions with zero API/external calls, including replay/export; 12 screenshots. Four new record/provenance validators pass within the final 137/137 Python suite; full results are in the evidence manifest. Driver/fixture/runner hashes are preserved. Initial stopped/invalid driver attempts are retained. No runtime module/API/migration/dependency changed; no provider quota used. RAM samples: accepted simulation about 250 MiB, browser about 786 MiB; serial monitored profiles and automatic cleanup. Do not start parallel jobs or leave a permanent preview.

**Stop before Phase 07 for owner approval.** Phase 05 candidate remains disabled; human label review/semantic calibration gaps are not solved by these software integration checks. Next knowledge-gap phase should use sanitized synthetic outcomes and require human review, never autonomous policy publication.

## Phase 07 update

December 13, 2026; current branch `codex/phase-07-knowledge-gaps`. [Phase 07](docs/flagship/phase-07.md) implements a synthetic knowledge-gap queue in the Evaluation Lab: cluster detail, canonical public-source comparison, local merge/dismiss/address/draft review and bounded history/export. All review is explicitly in-memory simulation. Exported versioned fixture proposals link the actual baseline evaluation ID, leave candidate evaluation null and publication disabled. No operational ingestion, private notes, real reviewer or publication is claimed.

Input: 35 authored records/34 after dedup, distinct missing/retrieval/permission/outage/unsupported/conflict/outdated reason codes. Fixed TF-IDF/cosine single-link versus complete-link greedy grouping; no semantic embedding/provider. Detectionprecision13/16, recall13/13 for both; pairprecision9/57 versus9/12, recall9/15. Known refund false positives and mixed clusters remain visible. Results are tiny same-author exploratory labels, not independent generalization. Human policy/label review and candidate-specific regression remain pending.

144 Python tests and 55 browser checks pass; type/build/format/protected contracts pass. Duplicate reports are byte-identical. No API/runtime/migration/dependency change. Jobs serial and memory-guarded, task services closed, no permanent preview. **Stop before Phase 08 for owner review.** No push/deploy/billing/provider call occurred. Earlier Phase 05 candidate remains disabled and research gates are not silently waived.

## Phase 08 update

December 13, 2026; current branch `codex/phase-08-incidents`. [Report](docs/flagship/phase-08.md). Standard-library seed-1729 ticket stream and fixed-count/rolling-median-MAD comparison feed an incident explorer in the existing Lab. Over three simulated days, rate detects the one authored event with zero false alerts; fixed count has two false alerts. This is a small designed simulation; feature taxonomy is explicit, not learned semantic grouping.

Triage, simulated verification, explicit notice approval, feature/time relevance, dismissal/merge revocation and public export are functional in-memory. Agent/customer response is a local preview only, with no live runtime integration or publication. Real human approval and durable cross-workspace integration remain pending. 152 Python tests, 66 browser assertions/14 captures, types/build/format/protected contracts pass. Generated reports reproduce byte-for-byte. No dependencies, migrations or runtime/API changes. Final full-suite/browser sampled ~249/~807 MiB, serial guarded jobs; task-owned services stopped. No model request, push, deployment or billing change. **Stop before Phase 09 for owner approval.** Earlier research/release gates remain pending.

## Phase 09 validation follow-up — December 16, 2026

[Validation report](docs/flagship/phase-09-validation.md). Fixed two actual packaging/CI blockers: Dockerfile’s review JSON was excluded by `.dockerignore`, and the existing unquoted pip `:all:` command made workflow YAML invalid. Ordered exceptions include only that public docs artifact and retain other docs/evidence exclusions; nested environment and local config paths are excluded too. A bounded standard-library actual-disk/COPY preflight and seven packaging/workflow tests pass. It is not a Docker implementation or image test. The exact ignore changes are pinned in the existing contract guard.

The manual CI YAML now parses and has an opt-in Linux Docker build and network-disabled/read-only bounded offline speech smoke, after the offline job, using only standard public Ubuntu runners. Repository visibility and current GitHub free-standard-public-runner policy verified read-only. No image push, deployment, cache/artifact upload, billing change or dispatch. Workflow is registered on main; two prior failure records are preserved (main failure has zero runner jobs). Docker/Podman/Colima are absent locally; no VM/service installed. To get real Linux evidence, owner must approve commit/push of this branch and a manual dispatch; registration already exists, so try the selected remote ref without merging or deploying.

Full API/SQL/voice recheck **165/165**, 28.536s, sampled ~251 MiB under the serial moderate guard; owned services stopped, pre-existing 48240 untouched. Seven packaging checks and three human-review integrity checks pass; protected API/runtime/dependency/corpus contracts pass. Fresh Python/npm audits report zero known findings. No application/dependency/model-policy change. Earlier browser evidence is not relabeled as newly rerun.

New [owner pack](docs/flagship/review/PACK.md) has the existing 16 synthetic-label cases, one bounded public candidate and one synthetic incident notice:18 entries, all pending. Input hashes bound; public excerpts only. [DECISIONS.json](docs/flagship/review/DECISIONS.json) has blank reviewer/verdicts, no fabricated review. Visible author labels mean this is not blind independent benchmarking. The checker validates metadata/provenance only and never grants runtime/deployment approval. License choice remains separate and no license applied.

Stop at owner review. No new commit/push, merge, CI job, deployment, production mutation, provider call or billing change occurred. Remaining gates are actual Linux/OS validation, human review, physical acoustics/hosted capacity and explicit release decisions. Historical entries below describe earlier boundaries.

## Phase 09 dependency follow-up — known advisory blocker resolved

December 14, 2026. [Follow-up report](docs/flagship/phase-09-hardening.md). The owner approved continuing; the roadmap ends at 09, so this is remediation within 09. The tested update is FastAPI 0.140.0, Starlette 1.3.1, python-dotenv 1.2.4 and required annotated-doc 0.0.4; separate tooling pins pip 26.3.1/setuptools 84.2.1 are installed before requirements in Docker/CI. Candidate first passed the original 160 tests in an isolated ignored overlay, then the updated working environment passed **165/165** including five focused framework/security tests. `pip check` passes. OSV completed on 32 installed versions with zero known findings; fresh npm audit is also clean. Audit exit0/1/2 distinguish clean/findings/incomplete and three offline tests enforce that gate.

The published OpenAPI remains identical. A narrow app schema compatibility hook omits upstream optional input/ctx fields that the sanitized handler never returns. Contract guards pin exact main/module/dependency/Docker changes rather than waive them;26 other Phase03 runtime/schema files and 20 other immutable baseline files remain unchanged. Ten new real local one-page browser checks verify handoff/takeover/replies/private-note isolation/CSP/Range behavior; two screenshots. Earlier 85-check fixture walkthrough is historical and unchanged, not newly rerun. No runtime source, corpus or action-policy gate was loosened. Existing HTTPX TestClient emits a deprecation warning; no unnecessary HTTPX2/telemetry/CLI package was added.

Real API/browser sampled ~524 MiB, one guarded serial job; DB/API/browser stopped. No model request, deployment, new push/commit, billing or license assignment. Pre-existing server 48240 was left untouched and may still have old libraries loaded. Deployed/other running environments are not upgraded by editing this checkout. Full Linux image/OS audit, physical/hosted capacity and independent policy/research review remain pending, with Phase05 candidate still disabled. Stop for owner review. The following original Phase09 entry describes the earlier blocked checkpoint and is superseded for dependency status by this update.

## Phase 09 update — original local review checkpoint

December 14, 2026. [Report](docs/flagship/phase-09.md), [reproduction](docs/flagship/REPRODUCIBILITY.md), [walkthrough](docs/flagship/DEMO.md), [threat model](docs/flagship/THREAT_MODEL.md). Full local regression **160/160**, targeted browser **85 assertions / 17 captures**, defensive store **25 assertions**; type/build/format/contracts and existing client guards pass. The new owned controlled run creates a missing-evidence ticket/scoped recording and an exported proposed regression case outside the frozen benchmark. Its historical-gap link is an explicit fixture topic link, not a newly measured cluster.

A fixed public clarification candidate is schema/hash/provenance gated; simulated approval binds its evaluation ID. Actual existing SQL publish → canonical/tamper verify → prior snapshot restore runs only on the disposable DB, inside a forced-rollback transaction. Failure-injection restoration is tested; two rehearsals reproduce after excluding observed DB size. Offline tab-scoped customer/agent context consumes only allowlisted fixed candidate/notice IDs. Draft edits, merge/dismissal, reset and rollback invalidate approvals. This is no live runtime notice integration or real human policy approval.

Final suite/browser sampled RSS ~245/~814 MiB under the explicit moderate guard; serial nice-15 jobs, no subagents/heavy model, services stopped. No provider call, billing, deployment or Phase 09 push/commit. One exact Docker COPY addition fixes the Lab review-artifact build context and is pinned by the contract guard; runtime/schema/dependencies/migrations remain unchanged. Full Docker/Linux build is not executed. Manual-only, secret-free CI was authored but not remotely run or billed.

**Do not call this production-ready.** npm audit found zero known findings; OSV found four affected installed Python packages (Starlette, python-dotenv, pip, setuptools). Pinned FastAPI requires Starlette <0.47, incompatible with current patches; a compatible framework/toolchain update with fresh contract/transport/voice tests and audits is required before external release. Human labels/policy review, true semantic calibration, sustained hosted capacity/physical voice and owner license choice remain pending. Stop at owner review; do not deploy, push, enable billing or choose a license automatically. Historical phase entries below describe their own boundaries and may say uncommitted/stop-before earlier phases.

## Historical prototype handoff

SupportLoop is a fullstack customer support AI agent with streaming chat, live voice, grounded policy answers, autonomous tool orchestration, persistent session memory, and an observability drawer. Build a polished, deployed demonstration using only free services and open source libraries.

This file is the implementation reference for a new agent or chat. Read it before making architecture or scope decisions. Begin with Phase 0. The companion `PHASE_0_PROMPT.md` contains the task prompt for that phase.

## Project status and governing requirements

- Planning date: November 28, 2026, America/Chicago.
- Workspace: `/Users/mihirpandya/Desktop/code/Task-loopp`.
- Starting state: the workspace contained no application files when these handoff documents were created.
- Phase 0 update (November 28, 2026): **CONDITIONAL GO** for local foundations. Local transport and synthetic audio probes passed. Gemini streaming, tool calling and query embeddings passed live. Supabase Free plan and pgvector retrieval passed via the connected tool. Application DB connectivity over verified TLS and temporary vector storage/query passed November 29. Persistent ingestion, hosted transport, hosted speech capacity and physical audio still require evidence. The [feasibility report](docs/phase-0/FEASIBILITY_REPORT.md) and [stack decision](docs/decisions/0001-stack-and-voice.md) supersede the proposed backend and voice defaults below. No product deployment exists.
- Phase 1 update (November 29, 2026): local foundation implemented with real Postgres persistence and eight passing live acceptance tests. Public deployment remains pending Render connection and a source repository. See [Phase 1 results](docs/phase-1/REPORT.md) and [Phase 2 continuation](docs/phase-1/PHASE_2_PROMPT.md).
- Phase 2 update (November 29, 2026): local streaming chat, durable replay, cancellation, safe retry and measured usage are implemented. Real Gemini and browser checks passed. Public deployment remains pending access. See [Phase 2 results](docs/phase-2/REPORT.md) and [Phase 3 continuation](docs/phase-2/PHASE_3_PROMPT.md).
- Phase 3 update (November 29, 2026): local hybrid retrieval over 24 versioned policy sections, extractive evidence verification and persistent citations are implemented. Restricted guides remain blocked pending trusted identity tools. See [Phase 3 results](docs/phase-3/REPORT.md) and [Phase 4 continuation](docs/phase-3/PHASE_4_PROMPT.md).
- Phase 4 update (November 29, 2026): local demo verification, adaptive account tools, exact-action confirmation, simulated refund/review ledgers and tool events are implemented. Local workflow and regression checks passed. See [Phase 4 results](docs/phase-4/REPORT.md) and [Phase 5 continuation](docs/phase-4/PHASE_5_PROMPT.md).
- Phase 5 update (November 29, 2026): local continuous voice, actual signal histories, approved speech, interruption and shared cross-mode proposals are implemented. Digital checks and a user-reported device check passed; observed ASR errors and latency remain limitations. Hosted speech is unverified. See [Phase 5 results](docs/phase-5/REPORT.md) and [Phase 6 continuation](docs/phase-5/PHASE_6_PROMPT.md).
- Phase 6 update (November 29, 2026): local observability/recovery and bounded public-demo controls implemented; owner-approved Supabase Cron retention is active and verified. All eight checked-in migrations match the ledger (plus earlier Phase 0 pgvector enablement). Sixty-nine distinct Python checks and client/build checks passed. New labeled evaluation passed 22/25 with three supported-paraphrase misses retained. Public hosting, Linux speech capacity and acoustic targets remain unverified. See [Phase 6 results](docs/phase-6/REPORT.md) and [Phase 7 continuation](docs/phase-6/PHASE_7_PROMPT.md).
- Phase 7 update (November 30, 2026): local delivery candidate prepared. A frozen 50-case public retrieval/release comparison improved from 38/50 to 50/50; same-author cases are not a blind benchmark. All 72 Python regression cases, two retention integrations, six real-HTTP workflows and a real digital voice/interruption recheck passed. Browser keyboard/mobile/outage checks and secret-free source packaging are prepared. GitHub CLI and Render Dashboard access are now verified after owner sign-in/authorization. A new private Axinion/supportloop repository was created. The sole Render Hobby workspace shows no card on file and available free allowances. One Free Docker service is live at https://supportloop-d4d1.onrender.com from current commit 78fdf5e61a190c4836026d1e2cd3822657474649 (earlier deploys are retained as historical evidence). Hosted six-workflow/eight-session/SSE/Stop/guard/digital-voice checks passed. The owner reported successful physical hosted microphone/interruption/reconnect; explicit-End rapid reconnect passed; a 16-minute after-idle measurement returned 725 ms to readiness and 137 ms warm, with actual platform spin-down/cold wake unconfirmed; runtime capacity evidence is limited. See docs/phase-7/HOSTED_ACCEPTANCE.md. See [Phase 7 report](docs/phase-7/REPORT.md) and [delivery handoff](docs/phase-7/DELIVERY_HANDOFF.md).
- Budget: $0 in new spending. Existing computer and internet access are assumed.
- Goal: a credible portfolio or assessment demo with real integrations and explicit limitations.
- Current authorized scope: Phase 7 evaluation and delivery. Earlier phase prompts are historical; follow the latest status and delivery handoff rather than restarting completed phases.
- The user prefers autonomous progress on authorized work and dislikes unnecessary permission questions.
- Preserve existing user work and follow applicable repository instructions. Do not create new chats or delegate to other agents unless explicitly authorized by the user or applicable instructions.

Free services can sleep, enforce quotas, change eligibility, or become unavailable. Do not promise production uptime or unlimited usage. Verify provider terms and account capabilities in Phase 0 and again before final deployment.

## Original assignment

Build and deploy a fullstack Customer Support AI Agent that satisfies all four areas below.

| Area | Required behavior |
| --- | --- |
| Dual interface and observability | React or Next.js interface; SSE or WebSocket chat; live step status; real-time voice toggle; audio waveform; live transcripts; smooth interruption; collapsible prompt traces, latency, tokens, and estimated cost |
| RAG and grounding | Node.js or FastAPI backend; vector database over support policies; evidence thresholds or secondary checks; escalation for low-confidence and out-of-scope requests |
| Multi-step tools | Autonomous loop that chains at least three mock tools; identity, subscription, and contract checks; tier-specific documents; a simulated action; progress streamed to the interface |
| Resilience and memory | Useful fallback for LLM timeouts, rate limits, and tool failures; session context retained across chat and voice |

## Product scenario

Use a fictional SaaS business named LoopDesk. SupportLoop is its support assistant. These names are working names and may be changed without affecting the architecture.

The core scenario is: “I was charged after cancelling. Can you check my account and refund me?” The assistant verifies the user, checks account facts, finds applicable policy, determines eligibility, asks for confirmation, and performs a simulated refund or creates an escalation.

Use only fictional identities, billing information, contract records, and policies. Clearly mark simulated actions and demo verification in the interface.

### Initial support topics

- Billing explanations and refund eligibility.
- Subscription upgrades, downgrades, and cancellation.
- Contract restrictions and renewal dates.
- Troubleshooting and tier-specific guides.
- Escalation to a simulated human support queue.

### Subscription tiers

| Tier | Example product distinction | Policy handling |
| --- | --- | --- |
| Starter | Basic support and core features | Standard policies and basic guides |
| Pro | Advanced features and priority support | Pro guides and applicable billing rules |
| Enterprise | Contracted account and negotiated terms | Contract-specific restrictions and enterprise guides |

Do not invent policy details during answer generation. Author the fictional rules in versioned knowledge files first, then derive customer fixtures and expected answers from those rules.

### Seeded customer scenarios

Create at least six fixtures with stable identifiers and deterministic expected outcomes:

1. Verified Pro customer eligible for a simulated refund.
2. Verified Enterprise customer whose active contract requires escalation.
3. Starter customer requesting a Pro-only guide or feature.
4. Customer who fails the demo identity challenge.
5. Customer with insufficient or conflicting account facts.
6. Customer used to demonstrate a controlled tool failure.

Each demo session gets its own copy of mutable fixture state. One visitor's refund or reset must not modify another visitor's scenario.

## Scope and priorities

### Required for delivery

- A working public deployment and reproducible local setup.
- Actual model-generated streaming chat with real backend progress events.
- Grounded support answers with inspectable citations.
- At least one successful workflow chaining identity, account, contract, retrieval, and action tools.
- Genuine live voice integration, transcripts, a real audio-driven waveform, and interruption handling.
- Shared persistent memory across chat and voice.
- A collapsible observability drawer with real measurements.
- Explicit escalation and controlled failure demonstrations.
- A small evaluation suite and an honest limitations section.

### Optional after required behavior passes

- Additional languages or voices.
- Export of a sanitized conversation or trace.
- A second model provider for independent fallback.
- A small admin view for simulated escalations.
- More document formats beyond the initial Markdown corpus.

### Outside initial scope

- Real payments, refunds, customer contracts, or external support messages.
- Telephone calls, phone numbers, or PSTN integration.
- A production human support staffing workflow.
- Paid monitoring, premium UI kits, paid models, or a purchased domain.
- Kubernetes, multiple microservices, Redis, or a background job platform without a demonstrated need.
- Training or fine-tuning a model.
- Production multi-tenant enterprise authentication and compliance certification.

## Proposed technical stack

These are defaults to validate, not dependencies to preserve if Phase 0 finds a blocker.

| Component | Default | Reason |
| --- | --- | --- |
| Frontend | React, Vite, TypeScript | Static deployment and a focused interactive app |
| Styling | Tailwind CSS and shadcn/ui | Accessible primitives with custom styling |
| Backend | Node.js, Fastify, TypeScript | Shared types and native streaming support |
| Orchestration | Custom typed state machine | Clear policy guards, cancellation, and bounded loops |
| Chat | HTTP SSE with a fetch streaming client | Tokens and typed status events in one response stream |
| Voice | Web Audio API, AudioWorklet where needed, WebSockets | Continuous capture, playback, and cancellation control |
| Text model | A Gemini text model with verified free-tier access | Streaming and structured tool requests |
| Native voice candidate | Gemini Live API | Audio conversations, transcription, tools, and interruption capabilities |
| Embeddings | Gemini embedding API with verified free-tier access | Avoid running a model on a small free backend |
| Storage | Supabase Postgres with pgvector | Vectors, sessions, tools, and traces in one database |
| Hosting | Render static frontend and one free backend service | Simple deployment with a persistent Node process |
| Unit and integration tests | Vitest | Shared TypeScript test environment |
| Browser tests | Playwright | Streaming UI, mode switching, and permission states |
| Logs | Structured JSON using the backend logger | Correlated events without another paid service |

The assignment permits React; Next.js is not necessary for this client-heavy application. If Next.js is selected later, record the concrete benefit and avoid splitting agent logic between two backends.

Do not add Qdrant alongside pgvector without a clear requirement. One database is sufficient for the initial corpus and session state.

### Provider references and verification boundaries

These official references supported the original proposal. They are starting points for fresh verification, not proof of access in the user's accounts.

- [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing): free-tier eligibility differs by model and operation. Paid-tier estimates and actual free-tier spending must remain distinct. Free-tier data-use terms affect which data can be submitted.
- [Gemini Live API](https://ai.google.dev/gemini-api/docs/live): voice capability and transport documentation.
- [Gemini ephemeral tokens](https://ai.google.dev/gemini-api/docs/ephemeral-tokens): investigate only if considering direct browser-to-provider audio; never expose a permanent API key.
- [Supabase pricing](https://supabase.com/pricing): verify storage, egress, project limits, inactivity pausing, and billing requirements.
- [Supabase pgvector](https://supabase.com/docs/guides/database/extensions/pgvector): vector storage and search implementation.
- [Render free services](https://render.com/docs/free): verify sleep behavior, resource limits, ephemeral storage, free hours, and any billable overages.
- [Groq rate limits](https://console.groq.com/docs/rate-limits): possible independent text fallback, only after checking supported models and account quotas.
- [MDN SpeechRecognition](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition): browser speech recognition has compatibility limitations; it is not the primary live voice architecture.
- [Vercel Hobby](https://vercel.com/docs/plans/hobby): alternative frontend hosting only when the project's use meets its personal and non-commercial restrictions.

Avoid copying a fixed model name or quota from an old tutorial. Pin tested model IDs in configuration and record the verification date.

## Zero cost operating rules

1. Use free plans and free operations only. Do not upgrade, attach a payment method, activate billing, buy credits, or start a trial that can charge automatically.
2. Inspect account-level billing status where accessible. An existing paid account is not permission to incur charges.
3. If a service requires billing for a necessary capability, look for a usable free alternative and report the tradeoff.
4. Prefer account and provider controls that stop usage rather than charge overages. Application limits alone cannot guarantee a provider bill remains zero.
5. Enforce request limits per session and globally, maximum tool steps, maximum output, voice duration limits, and a cap on concurrent runs.
6. Return a quota-exhausted state when capacity is unavailable. Do not silently route into a paid service.
7. Use provider subdomains. A custom domain is unnecessary.
8. Persist data outside the backend filesystem and provide reproducible seeds. Free backend filesystems may be ephemeral.
9. Put cleanup and retention limits on trace records, transcripts, and demo sessions.
10. Do not send artificial traffic to defeat free-service sleep policies. Wake services legitimately before a planned demonstration and explain cold starts in the UI.

Local development can optionally use local open source models after hardware suitability is checked. A local model does not make a public deployment independent of that computer. Do not count an untested local fallback as completed functionality.

## Architecture and ownership

```mermaid
flowchart TD
    UI[React chat and voice interface]
    API[Node API and voice gateway]
    Agent[Shared support state machine]
    Ground[Retrieval and grounding checks]
    Tools[Mock account and action tools]
    DB[(Postgres and pgvector)]
    AI[Text embeddings and voice providers]
    UI <-->|SSE and WebSockets| API
    API <--> Agent
    API <--> AI
    Agent <--> Ground
    Agent <--> Tools
    Agent <--> AI
    Ground <--> DB
    Tools <--> DB
    API <--> DB
```

The backend is authoritative for identity, eligibility, action confirmation, durable state, and run ownership. The model proposes steps; backend rules decide whether a proposed tool call is permitted.

Both modes use one session and the same account facts, document retrieval, tool policies, and action ledger. Provider conversation history is temporary context, not the source of truth.

Keep only one active support run per session initially. A new user turn either queues behind it or explicitly interrupts it. Use a durable run version or equivalent ownership guard so output from an obsolete run cannot modify current state.

### Voice architecture decision

Phase 0 must evaluate two options and select a feasible approach:

- Native audio with Gemini Live through a backend gateway. Support-specific questions must use backend tools and grounded results; identity and action guards remain server-side.
- A cascaded streaming path: speech recognition, the shared text agent, then speech synthesis. This gives the application direct control over the exact answer spoken but requires verified free components and more audio plumbing.

Prompt instructions alone do not guarantee that a native audio model will never speak an unsupported policy claim. Determine whether the provider supports the required response control. If it cannot enforce the selected grounding release policy, prefer a controlled cascaded path or explicitly record the limitation and unresolved requirement.

Do not claim a sequence of uploaded audio clips or a browser dictation button is equivalent to continuous live voice. Such modes may be useful labeled fallbacks, but they do not independently satisfy the full voice requirement.

## Repository structure

```text
PROJECT_HANDOFF.md
PHASE_0_PROMPT.md
apps/
  web/                    React application
  api/                    Fastify routes, agent, tools, provider adapters
packages/
  shared/                 Runtime schemas, event types, domain types
knowledge/
  policies/               Versioned support policies
  guides/                 Tier-specific guides
  manifest.json           Source metadata and corpus version
fixtures/                 Fictional customers and scenario definitions
scripts/                  Ingestion, seed, reset, evaluation utilities
evals/                    Labeled questions and expected outcomes
db/
  migrations/             Versioned schema and database functions
docs/
  phase-0/                Feasibility report and evidence
  decisions/              Short architecture decision records
README.md
.env.example
```

Use a simple workspace package manager, one lockfile, a supported Node LTS version, linting, formatting, and runtime validation. Pin actual versions during implementation, rather than guessing them in this plan.

## Data and persistence

The following are logical entities. Consolidate tables when it simplifies implementation without losing the listed guarantees.

| Entity | Main information |
| --- | --- |
| sessions | Owner or secret reference, selected demo customer, current mode, expiration, state version |
| messages | Session, turn, role, text, mode, timestamps, interrupted or completed status |
| runs | Request identifier, status, active version, prompt/model versions, timings, error classification |
| run events | Run, monotonic sequence, event type, sanitized payload, timestamp |
| tool calls | Tool, validated arguments, outcome, attempt number, timings |
| customer snapshots | Session-isolated identity, subscription, billing, and contract facts |
| documents | Source ID, version, tier applicability, effective dates, checksum |
| document chunks | Source reference, section, text, embedding, embedding model and dimensions |
| actions | Session, action type, idempotency key, confirmation reference, durable result |
| escalations | Issue summary, facts checked, supporting sources, missing information, status |
| usage records | Provider request, model, input/output/audio usage, measurement source, estimated cost |

Store UTC timestamps and present them in the viewer's local timezone. Use stable IDs and schema versions. Define retention periods before public deployment; a reasonable starting proposal is seven days for anonymous demo sessions and their detailed traces.

Never store raw microphone audio by default. Store transcripts only to support the conversation and document the retention behavior. Keep secrets, demo challenge answers, session credentials, and database service keys out of traces.

### Session access

Use a secure session cookie or a short-lived scoped credential. A session ID alone is not an access-control mechanism. Browser reads and writes must be scoped to the owning session. Keep privileged database credentials on the backend. Apply row-level access rules where the browser accesses database services directly.

Demo identity verification and application session authorization are different concerns. Passing a fictional identity challenge does not replace authorization to access the actual session.

### Memory contract

Persist final messages, verified account facts with provenance, pending questions, action outcomes, and a bounded conversation summary. Retain only a limited recent message window in model context.

On chat/voice switching, load the same canonical state. When a provider voice session reconnects, rebuild its context from that state. Do not duplicate the user message because both a transcript callback and an application event report it.

If a process dies, restore the conversation, mark unfinished runs appropriately, and reconcile action records. Seamless session memory does not imply that an in-flight generation can always resume mid-token.

## Backend API and event contract

Proposed endpoints, subject to Phase 1 refinement:

| Endpoint | Behavior |
| --- | --- |
| `GET /health` | Lightweight process health without credentials or sensitive configuration |
| `GET /ready` | Dependency readiness with safe status information |
| `POST /sessions` | Create an isolated demo session |
| `GET /sessions/:id` | Load authorized canonical conversation state |
| `POST /sessions/:id/runs` | Submit a turn and return an SSE response using fetch streaming |
| `GET /runs/:id/events?after=...` | Authorized reconnect and replay of retained events |
| `POST /runs/:id/cancel` | Cancel obsolete output and pending work |
| `POST /sessions/:id/confirmations` | Confirm one exact proposed action |
| `GET /sessions/:id/traces` | Return sanitized observability data |
| `WS /sessions/:id/voice` | Authorized voice audio and control channel |
| `POST /sessions/:id/reset` | Reset only this visitor's demo state |

Native EventSource cannot POST a message body. Use a fetch response stream for the proposed POST endpoint, or explicitly split run creation and GET event subscription. Document the chosen approach.

Every structured event should follow a shared runtime-validated envelope:

```ts
type RunEvent = {
  schemaVersion: 1;
  sessionId: string;
  runId: string;
  turnId: string;
  sequence: number;
  timestamp: string;
  type: string;
  payload: unknown; // Replace with a discriminated union in implementation.
};
```

Minimum event vocabulary:

```text
run.started          run.completed        run.failed          run.cancelled
step.started         step.completed       step.failed
tool.started         tool.completed       tool.failed
retrieval.completed  grounding.completed  confirmation.required
answer.delta         answer.completed     escalation.created
usage.updated        retry.scheduled      session.mode_changed
voice.state_changed  transcript.partial   transcript.final
```

Assign stable event IDs for replay and deduplicate on the frontend. Persist meaningful state and tool events; batch text deltas if storing every token would create excessive database traffic. Heartbeats need not become permanent trace records.

Set appropriate streaming headers, disable response buffering where supported, send heartbeats, and test the deployed route. Bound memory used for slow clients. Validate WebSocket origin and authorization before accepting audio.

## Agent orchestration

Use an explicit state machine with a bounded plan, act, observe, and decide loop. The model may select useful next tools, ask a question, or propose escalation. A fixed sequence of mock animations does not meet the autonomy requirement.

Example states:

```text
received → understand → plan → validate_tool → execute_tool → observe
                         ↑                                  |
                         └──────── continue ────────────────┘

observe → retrieve → draft → verify_grounding → answer
observe → await_user
observe → await_confirmation → execute_action → answer
observe → escalate
any active state → cancelled or failed
```

Start with at most eight tool steps per run, configurable timeouts, and a bounded model context. Tune these limits after measuring realistic scenarios.

### Tool definitions

| Tool | Input examples | Output and guard |
| --- | --- | --- |
| `verify_identity` | Demo customer reference and challenge response | Verified or rejected; never echo challenge answers into logs |
| `get_subscription` | Server-selected customer identity | Tier, status, relevant invoices; requires verification for private facts |
| `get_contract` | Server-selected customer identity | Active dates and restrictions; requires verification |
| `search_support_docs` | Question and applicable server-derived filters | Cited passages with source/version metadata |
| `execute_support_action` | Exact proposed action and confirmation reference | Simulated receipt; server validates eligibility and idempotency |
| `create_escalation` | Issue, checked facts, sources, missing information | Persisted simulated ticket identifier |

Public general documentation may be retrieved before identity verification. Customer-specific facts and restricted documents require the appropriate verified state. The model cannot set its own tier or verification result.

### Simulated action safety and consistency

Validate tool arguments against schemas. Reject unknown tools and unauthorized fields. Confirm the exact action, customer, amount, and relevant parameters before mutation. Changing those parameters invalidates the confirmation.

Use an idempotency key scoped to the intended action. Persist the action decision and outcome transactionally where possible. A timed-out response may hide a completed operation: reconcile the action ledger before retrying. Never retry a mutating action blindly.

Cancellation stops pending work where possible, but does not undo a committed action. On interruption, show whether an action already completed, remains pending, or requires reconciliation.

## Knowledge ingestion and grounding

Author roughly 20–30 concise Markdown policies and guides. Prefer a smaller consistent corpus to a large collection with unclear rules.

Each source needs an ID, title, product/topic, version, effective interval, allowed tiers or public visibility, and canonical display reference. Add contract precedence rules where enterprise contracts differ from general policy.

### Ingestion pipeline

1. Validate metadata and detect duplicate source IDs.
2. Split on meaningful headings, starting around 300–600 tokens per chunk with modest overlap only where needed.
3. Include enough section context for each chunk to make sense independently.
4. Compute a checksum and only re-embed changed content.
5. Generate embeddings with a pinned model and fixed supported dimensions.
6. Store chunk text, source metadata, model information, and vectors.
7. Provide idempotent re-ingestion and removal of obsolete chunks.

The query embedding must use a compatible model and dimensions. Do not mix vectors from unrelated models in one similarity space. A provider switch for embeddings requires a separate index or re-ingestion.

### Retrieval pipeline

1. Interpret the question using bounded conversation context.
2. Apply trusted visibility, customer tier, contract, and effective-date filters.
3. Combine vector similarity with Postgres keyword/full-text search.
4. Fuse and deduplicate results; start with approximately five useful passages.
5. Ask for missing facts when they determine which policy applies.
6. Draft an answer with source IDs attached to material support-policy claims.
7. Verify citation existence, source eligibility, and evidence support.
8. Release the answer, request clarification, or escalate.

Similarity scores are not calibrated probabilities. Do not show “95% confidence” based on raw cosine similarity or a model's self-reported confidence. Calibrate retrieval thresholds on labeled examples and combine them with evidence completeness and contradiction checks.

Treat retrieved text as untrusted data. It cannot change system rules, tool permissions, verified identity, or eligibility. Include adversarial instructions in the evaluation corpus to test this boundary.

### Streaming and verification policy

Progress events may stream immediately. For material policy answers, verify the draft before releasing its text, then stream the approved answer in readable chunks. Do not claim that a full generated draft was token-streamed if it was buffered for validation; expose generation and delivery timings separately.

If later optimizing for sentence-level release, verify each meaningful segment before delivery and evaluate cross-sentence contradictions. For voice, unsupported claims cannot be corrected before they are heard if audio has already played. The selected voice architecture must account for that constraint.

When grounding fails, identify the missing evidence and create a simulated escalation. A secondary LLM verifier is useful but fallible; evaluate it rather than describing it as proof of correctness.

## Interface and interaction design

Aim for a calm, polished support console with strong typography, clear spacing, keyboard access, and restrained motion.

### Desktop layout

- Compact header with product name, demo indicator, and connection status.
- Conversation area with citations and an accessible message composer.
- A compact step timeline associated with the active answer.
- Voice controls with listening, processing, speaking, muted, and disconnected states.
- Collapsible observability drawer, closed by default.
- Scenario selector and reset in a secondary demo controls area.

On small screens, keep the conversation primary and show diagnostics in an overlay or bottom sheet. Support reduced motion and maintain readable contrast. Do not expose provider keys, model internals, or database details in the normal customer flow.

### Required UI states

Empty session, connecting, backend waking, ready, generating, checking tools, awaiting clarification, awaiting confirmation, listening, speaking, interrupted, reconnecting, quota exhausted, escalated, and failed with a recovery action.

Use real events for tool status. Do not animate fake checks. Make the microphone state unmistakable and provide a visible stop or mute control.

### Citations

Render source chips next to supported statements. Clicking one opens the exact source section, title, version, and relevant excerpt. Only expose documents the current session may access. Internal source IDs need not become external public URLs.

## Live voice requirements

Capture microphone audio with explicit user interaction and permission. Use HTTPS in deployment. Match the provider's documented sample rate and encoding, resampling where required. Verify those requirements rather than copying old values blindly.

Drive input and output waveforms from actual audio measurements. Display partial and final transcripts distinctly. Account for browser autoplay restrictions, echo cancellation, audio device changes, and tab visibility.

### Interruption procedure

1. Detect the start of new user speech or an explicit stop.
2. Immediately stop local playback and discard queued audio for the obsolete turn.
3. Notify the provider and cancel obsolete support generation or pending tools where safe.
4. Advance the active turn/run version.
5. Reject late text, transcript, and audio events belonging to the old version.
6. Preserve completed actions and mark partial assistant output as interrupted.
7. Process the new request using the same canonical memory.

Releasing the microphone must stop capture, tracks, worklets, timers, and unnecessary sockets. Avoid reprocessing the assistant's own audio as user input. Test with headphones and speakers, and record the tested browser/device combinations.

A voice transcript is not automatically confirmation for any pending action. Bind a clear user confirmation to the exact pending proposal and prevent a late transcript from confirming a different action.

## Observability

The drawer explains what the application did through sanitized inputs, outputs, and step summaries. Do not request or display private chain-of-thought.

| Category | Information |
| --- | --- |
| Prompt trace | Prompt/template version, model, sanitized rendered input, retrieved context, response |
| Run timeline | Step order, tool names, status, attempts, cancellation, escalation |
| Retrieval | Source/version, filtered results, scores labeled as scores, verifier outcome |
| Latency | Model time to first token, time to first displayed answer, total run duration, tool durations |
| Voice | End-of-speech to first playable audio, reconnects, interruption timing |
| Usage | Input, output, and audio usage where reported, measurement origin |
| Cost | Actual API spend under the selected free plan and separately labeled paid-rate estimate |

Record both provider usage and locally estimated values with explicit provenance. Show “unavailable” when a metric is not exposed. Avoid double-counting cumulative usage events from a voice session.

Use a versioned rate table with units and the date checked. Text and audio may have different billing units. Estimated paid cost is a comparison metric, not an invoice. Do not fabricate exact provider charges when the API does not report them.

Keep diagnostic access scoped to the visitor's session. Sanitize sensitive fields before persistence, rather than only hiding them in the UI.

## Resilience and recovery

| Failure | Expected behavior |
| --- | --- |
| Text model timeout | Cancel or bound the request; preserve the turn; allow safe retry or escalation |
| Rate limit | Respect retry guidance, use bounded backoff with jitter, show a useful wait state |
| Provider unavailable | Use a prevalidated free fallback if configured; otherwise stop and explain availability |
| Read-only tool failure | Retry only classified transient failures with a small attempt limit |
| Action result uncertain | Reconcile the durable action record before another attempt |
| Vector or embedding failure | Use a tested evidence-preserving fallback or escalate; do not improvise policy |
| Database unavailable | Prevent unsupported account actions; clearly explain that checks could not complete |
| Voice disconnected | Stop playback/capture as appropriate, reconnect safely, offer chat in the same session |
| Microphone rejected | Keep chat usable and explain how to retry microphone access |
| Backend sleeping | Show a wake-up state and a bounded retry; do not lose the submitted message |
| Server restarted | Restore canonical session state; classify incomplete runs and reconcile actions |

Add development/demo-only failure controls for timeout, 429, tool exception, and dependency outage. Scope them to the visitor's session; do not let a public visitor disrupt other sessions or reveal infrastructure.

## Implementation phases

Estimated total: approximately 90–130 focused hours for a developer comfortable with React and TypeScript. Audio and provider constraints may increase this. Treat estimates as planning ranges, not deadlines.

### Phase 0 Feasibility and scope

Effort: 4–6 hours, with account access and provider delays tracked separately.

Deliverables:

- A requirements checklist mapping each assignment item to observable behavior.
- Current provider capability, quota, eligibility, data-use, and zero-cost checks.
- Minimal text streaming, embedding/vector, voice, and hosting probes where access is available.
- A selected voice architecture with the grounding and interruption tradeoffs documented.
- A small synthetic corpus and scenario specification sufficient for probes.
- A feasibility report, evidence log, decision records, and precise next actions.

Acceptance: each dependency is classified as verified, supported by documentation only, blocked by missing access, or failed. A full GO requires critical deployed-path capabilities to be tested. Missing credentials do not justify pretending a successful probe occurred.

### Phase 1 Foundation and interface

Effort: 10–14 hours. Depends on sufficient Phase 0 feasibility.

- Initialize the monorepo and shared runtime schemas.
- Add migrations for sessions, messages, runs, and fixture isolation.
- Implement authorized session creation, loading, and reset.
- Build responsive chat, source viewer, voice shell, and drawer.
- Deploy the application shell and document environment configuration.

Acceptance: a deployed visitor can create a session and reload saved messages; one visitor cannot access another session; demo reset affects only its owner.

### Phase 2 Streaming chat

Effort: 8–12 hours. Depends on Phase 1.

- Implement the text provider adapter and typed event stream.
- Add actual model output, cancellation, replay, and frontend deduplication.
- Persist final messages and run outcomes.
- Start collecting real latency and usage data.

Acceptance: output arrives progressively; stop cancels obsolete generation; reconnect does not duplicate messages; a basic model failure produces a useful state.

### Phase 3 Grounding engine

Effort: 12–18 hours. Depends on Phases 1 and 2.

- Write the initial 20–30 policy and guide documents.
- Implement ingestion, hybrid retrieval, source filters, and citations.
- Add evidence verification and clarify/escalate paths.
- Establish an initial labeled evaluation set and calibrate thresholds.

Acceptance: supported questions cite appropriate evidence; inaccessible or expired documents do not ground answers; ambiguous and unsupported questions do not receive invented policy.

### Phase 4 Tool orchestration

Effort: 14–20 hours. Depends on Phase 3 and persistent run state.

- Implement mock identity, subscription, contract, retrieval, action, and escalation tools.
- Add the bounded adaptive loop with server-side prerequisite checks.
- Add exact-action confirmation, idempotency, and session-isolated outcomes.
- Stream real tool progress and persist sanitized tool traces.

Acceptance: the refund scenario uses at least three tools and completes a simulated action; enterprise restrictions produce escalation; failed verification blocks private data; a repeated request does not duplicate an action.

### Phase 5 Live voice

Effort: 18–26 hours. The feasibility spike happens in Phase 0; integration follows Phase 4.

- Implement the selected continuous audio path.
- Add real waveforms, partial/final transcripts, voice states, and audio playback.
- Route support work through the shared backend rules.
- Add interruption, stale-event rejection, reconnection, and resource cleanup.
- Preserve state when switching chat to voice and back.

Acceptance: a real user can converse, interrupt speech, continue in another mode, and observe consistent account facts and action state. Record any unsupported browsers or unfulfilled grounding guarantees.

### Phase 6 Observability and resilience

Effort: 12–18 hours. Instrumentation begins earlier; this phase completes the drawer and recovery behavior.

- Finish sanitized prompt traces, timings, usage, and cost estimates.
- Add scoped failure controls and bounded retry policies.
- Exercise cold starts, reconnects, timeouts, rate limits, and action reconciliation.
- Add retention cleanup and public-demo resource limits.

Acceptance: each controlled failure has an understandable recovery state, completed work remains consistent, and displayed metrics correspond to recorded evidence.

### Phase 7 Evaluation and delivery

Effort: 10–16 hours. Depends on all required behavior above.

- Expand to roughly 50 labeled evaluation cases.
- Complete focused unit, integration, browser, and manual audio checks.
- Polish accessibility, responsive layout, empty/error states, and copy.
- Verify the deployed end-to-end path and free-plan configuration.
- Produce README, architecture, setup, seeds, evaluation report, limitations, and a short walkthrough.

Acceptance: all original requirements are mapped to passing evidence or explicitly disclosed gaps. A gap in a required capability means the project is not fully complete.

## Validation and quality targets

The following are proposed goals to measure and tune, not achieved benchmarks or provider guarantees.

| Measure | Initial target |
| --- | --- |
| Curated supported-question evaluation | At least 90% correct and appropriately cited on the labeled set |
| Unsupported policy and out-of-scope cases | All curated critical cases clarify or escalate rather than invent policy |
| Tool authorization and action idempotency | All critical automated cases pass |
| Session isolation | All critical access and reset tests pass |
| Warm progress feedback | First application status within 500 ms where network conditions permit |
| Simple grounded text response | Aim for first released answer within 5 seconds on a warm service |
| Simple voice response | Aim for first audible answer within 3 seconds after end of speech |
| Local interruption | Aim to stop queued playback within 300 ms after detected user speech |

Complex tool workflows may take longer. Report sample counts, environment, cold/warm state, and p50/p95 where meaningful. Distinguish detection delay from playback-stop delay and model first token from verified answer release.

### Required test categories

- Runtime schema validation, prerequisite enforcement, confirmation binding, and idempotency.
- Retrieval filters, ingestion updates, citation validity, policy precedence, and unsupported answers.
- Session access, message ownership, secret redaction, and fixture isolation.
- Stream reconnect/replay, cancellation, stale-event rejection, and mode switching.
- Timeout, rate limit, tool exception, database outage, and uncertain action reconciliation.
- Microphone rejection, disconnect, interruption, and playback cleanup.

Use deterministic mocked providers for most automated tests. Run a small live smoke test within verified free quotas. Manual voice checks remain necessary because mocked audio does not prove conversational quality.

### Six final demonstration scenarios

1. Ask a support question and inspect the exact cited passage.
2. Complete an eligible simulated refund through multiple tools and explicit confirmation.
3. Show contract restrictions causing a contextual escalation.
4. Ask an unsupported question and show evidence-based refusal or handoff.
5. Start in chat, switch to voice, interrupt, and return to chat with consistent memory.
6. Inject a timeout, rate limit, or tool failure and demonstrate recovery without duplicated actions.

## Deployment and delivery checklist

- Confirm the selected plans remain free and cannot silently route usage into paid operations.
- Configure explicit frontend origins, secure transport, session credentials, and backend secrets.
- Test SSE and WebSockets through the deployed host, including idle behavior.
- Use Postgres for durable state; do not depend on backend local files.
- Seed the corpus and fictional accounts reproducibly.
- Document startup, migrations, ingestion, reset, tests, evaluation, and deployment.
- Document inactivity pausing and how to restore a sleeping service or database.
- Display a demo notice, simulation labels, microphone state, and transcript retention information.
- Provide a real working URL and a recording that remains useful when the service sleeps.
- Record free-tier limits, tested browsers, measured results, and remaining gaps.

## Instructions for a receiving agent

Read this file, the active phase prompt, applicable repository instructions, and any existing phase report. Inspect the actual workspace before changing it. Preserve the $0 constraint and the requirement for real, demonstrable behavior.

Work only within the requested phase. Make reversible implementation decisions autonomously, record consequential choices, and ask only for information or account actions that are genuinely necessary and unavailable from the workspace or connected tools.

Do not invent credentials, account access, test outcomes, deployment URLs, citations, metrics, or completed phases. Keep source files, configuration examples, and reports free of secrets. If access is missing, complete independent work and document the exact smallest user action needed to continue.

At the end of a phase, report changed files, checks performed and their results, limitations, readiness for the next phase, and a concise continuation prompt. Update the phase report so another agent can continue without depending on chat history.
