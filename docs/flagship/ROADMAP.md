# SupportLoop — Flagship Upgrade Specification

**Repository:** https://github.com/Axinion/supportloop  
**Purpose:** Implementation brief for Codex, to be executed incrementally against the existing repository.  
**Target:** A polished, trustworthy AI support platform with a reproducible agent reliability laboratory and closed-loop support intelligence.  
**Budget:** $0 additional spend; no paid API, cloud GPU, subscription, or infrastructure dependency.  
**Development hardware:** MacBook Pro M2, 8 GB RAM, 512 GB storage.

## 1. Product vision and scope

SupportLoop should demonstrate an end-to-end loop: customer interaction → grounded resolution or human handoff → recorded outcome → evaluation → discovery of recurring failures → reviewed knowledge or incident improvements → regression-tested release. It is a fictional LoopDesk environment, not a production help desk handling real accounts or payments.

### Selected upgrades

1. Premium UI redesign (first, after a short baseline audit).
2. Support agent workspace, including the minimum human handoff needed to make it functional.
3. AI Evaluation Lab.
4. Knowledge Gap Intelligence.
5. Calibrated uncertainty and selective escalation.
6. Digital Twin and multi-turn simulations.
7. Incident Intelligence.
8. Observability and conversation replay.

Security, resilience, accessibility and cost controls are cross-cutting acceptance requirements, not separate large products. Do not build a generic workflow designer, full CRM, unrelated self-service suite, new voice engine, or autonomous knowledge publication unless separately approved. Preserve current voice capabilities and account workflows.

### Objectives

- Product: visually coherent customer, agent and engineering workspaces; useful rather than decorative dashboards.
- Engineering: safe state transitions, deterministic replay, authorization, auditability, reliable failure recovery and bounded resources.
- Research: reproducible comparisons of retrieval and decision policies, held-out evaluation, calibrated uncertainty and repeated-run agent reliability.
- Applied ML: detect missing knowledge and emerging incidents from simulated support conversations, with measurable accuracy and human review.
- Portfolio: public demo with offline seeded mode, clear architecture, reproducible experiments, documented limitations, and honest measured results.

## 2. Codex operating contract

Read `README.md`, `PROJECT_HANDOFF.md`, `docs/ARCHITECTURE.md`, `SUBMISSION.md`, existing phase documents, migrations, tests, frontend and backend before modifying anything. Treat the repository as the source of truth; paths and implementation suggestions below are not claims that these components already exist. Inspect git status, branch and uncommitted user changes. Do not overwrite them. Record baseline commit, environment, commands, outcomes and known failures. Do not perform destructive database resets, deploy, push, change billing, or mutate connected production resources without explicit approval.

Execute one phase at a time. Before each phase, produce a concise change list, dependency check, migrations and acceptance tests. Implement small vertical slices, run relevant checks, fix regressions, and update `PROJECT_HANDOFF.md` plus a new `docs/flagship/phase-NN.md`. Stop at each phase boundary for review; do not silently skip tests or advance on failed gates. Keep an `docs/flagship/STATUS.md` tracker with phase status, commit SHA, outstanding blockers, measured results and next step. Never invent test results, screenshots, performance metrics, or completion status. Use fixtures marked synthetic and demo results marked as such. Prefer existing dependencies and patterns; justify new dependencies, pin versions and update notices. Keep secrets out of files, prompts, logs and frontend bundles.

### Non-negotiable invariants

- Preserve same-origin SSE chat, reconnect/Stop/Retry, durable ordered events, voice WebSocket and epoch-based interruption behavior.
- Preserve server-owned identities, owner-cookie isolation, private schema, expiry and version checks, canonical citation validation, policy precedence and permissions.
- Preserve exact unexpired confirmations, atomic simulated action receipts and idempotency. No LLM output authorizes or executes an action on its own.
- Keep raw microphone audio unpersisted. Redact traces and avoid logging secrets, raw sensitive content or hidden model reasoning.
- Keep existing quota reservations, retention and stale-lease recovery; do not extend retention or expose operational data publicly by default.
- Existing architecture documents describe 24 policy chunks, hybrid pgvector/keyword retrieval, a 50-case same-author development evaluation, Gemini free usage, Supabase and one Render Free worker. Verify these facts against current code. Treat old evaluation results as baseline, not independent evidence.
- Separate fixture clock (currently documented as November 28, 2026) from real session expiry; make simulated time explicit.

## 3. Target architecture and cost envelope

Retain React/Vite/TypeScript + FastAPI + private PostgreSQL/pgvector + existing Gemini adapter and offline Vosk/eSpeak speech. Use existing packages wherever possible. Candidate UI additions: shadcn/ui-compatible components, Lucide, Tailwind only if incremental integration is justified, Recharts or lightweight SVG charts; no paid assets. Use Python standard library plus NumPy/scikit-learn where justified for local analytics; avoid a second hosted service, Redis, Celery, Elasticsearch, large local LLMs or GPU training. Run heavy evaluation and simulation locally, sequentially or with bounded concurrency; import compact sanitized aggregate artifacts into the demo. Keep the hosted worker lightweight.

```mermaid
flowchart LR
    C[Customer portal] --> A[FastAPI support runtime]
    A --> P[Policy retrieval and guarded tools]
    A --> E[Durable events and receipts]
    A --> H[Escalation queue]
    H --> W[Agent workspace]
    E --> T[Trace and replay]
    E --> I[Knowledge and incident intelligence]
    I --> R[Human review]
    R --> K[Versioned knowledge candidates]
    K --> L[Local evaluation and simulation lab]
    L --> G[Regression release gate]
    G --> P
```

### Zero-cost safeguards

Keep Gemini project unbilled and explicit free confirmation; use no paid fallback. Verify provider model availability, quotas and service limits from official docs before changing configuration. Keep existing configured reservation ceilings unless stricter limits are required. Make quota exhaustion a normal state. Provide a fully deterministic fixture provider and seeded read-only demonstration mode that works without Gemini and ideally without external database access (fixture-backed views; do not pretend to persist real actions). Local integration can use existing Supabase free project or an isolated local PostgreSQL instance if already available; no mandatory Docker Desktop purchase or heavy multi-service stack. Never silently switch from fixture to paid/live execution. Document live vs replay vs simulation in UI. Track database size, event retention, request concurrency and resource usage. Benchmark memory locally; do not infer sustained hosted capacity from build metrics. If hosted constraints are exceeded, disable optional heavy functionality there and retain offline artifacts. Free hosting and quotas may change; $0 is a design constraint, not a guarantee of indefinite service availability.

## 4. Phase 00 — Baseline and contracts (blocking preflight)

**Objective:** establish a safe baseline before visual work; no unnecessary rewrite.

- Inventory current routes, API contracts, state hooks, components, session and tool state transitions, existing tests, schema and fixture sets. Inspect `apps/web/src/main.tsx`, `style.css`, `use-chat.ts`, `use-voice.ts`, `account-controls.tsx`, `apps/api/tests/`, `db/migrations/`, `knowledge/policies.json`, `scripts/phase-*/` and deployment settings.
- Run available existing checks: `npm ci`, `npm run lint`, `npm run format:check`, `npm run build`, and `.venv/bin/python -m unittest discover -s apps/api/tests -v` with documented isolated prerequisites. Do not consume live quota automatically; report unavailable dependencies. Record current screenshots and key workflows at desktop/mobile sizes where browser tooling is available.
- Define reusable fixture scenarios for customer, agent and engineering roles; inventory permissions and data retention. Define metric/event vocabulary and data provenance (live, fixture, replay, simulation).
- Identify smallest non-breaking UI refactor; retain current API semantics and hooks.

**Exit:** baseline report, risk list, protected contract tests, screenshot inventory or explicit blocker, phased backlog. No baseline failure concealed.

## 5. Phase 01 — Premium UI and application shell

**Objective:** first visible upgrade; deliver a polished application without waiting for new ML features.

### Visual direction

Use Linear-inspired restraint, Intercom-style conversation layouts and Langfuse-style trace views as design references, not clones. Design a distinct SupportLoop identity: neutral graphite/slate surfaces, restrained indigo accent, semantic status colors, clear type scale, compact spacing, subtle borders, minimal shadows and purposeful motion. Light/dark/system themes. Avoid gradients everywhere, oversized cards, excessive badges, glassmorphism, fake data and template-looking landing pages. No paid fonts; use system stack or properly licensed bundled fonts. Create responsive desktop, tablet and mobile layouts, keyboard navigation and reduced-motion behavior.

### Build

- Extract design tokens for colors, spacing, typography, radius, elevation and focus; consolidate existing styling instead of duplicating systems. Use reusable buttons, forms, menus, dialogs, tabs, badges, tables, empty states, skeletons, errors and accessible toasts.
- Build shared app shell with collapsible sidebar, breadcrumbs, workspace selector, theme control, command palette (only functioning commands), contextual header, and responsive navigation. Keep existing chat route reachable via stable URLs.
- Customer workspace: conversation sidebar, searchable history, message grouping, composer, Stop/Retry, citation drawer showing source/version, account-action cards with exact confirmation, voice controls and reconnect/quota/error states. Preserve focus and scroll during streaming. Use actual transcript and audio state for voice indicators, not fake waveforms.
- Agent and Engineering navigation: create routes only as features become usable; future screens may be clearly marked previews backed by seeded fixtures, never presented as live operational features. Keep navigation concise: Customer, Inbox, Knowledge, Incidents, Evaluation, Simulations, Traces, Settings.
- Add a fixture demo mode with clear banner, useful seeded scenarios and honest limitations. Design overview panels with measured or explicitly synthetic metrics; hide unavailable metrics rather than fill with zeros.
- Include responsive breakpoints around 375, 768, 1024 and 1440 px; handle long citations, text, keyboard and empty history. Use accessible status announcements for completed messages rather than every streamed token.

### Acceptance

Existing chat, citations, verification, refund confirmation, history, cancellation, reconnect and voice continue to work. No horizontal overflow at 375 px. Keyboard-only navigation, visible focus, reduced motion, sufficient contrast (WCAG AA target), modal focus restoration and usable dark/light modes. Automated Playwright smoke tests where supported, manual visual review, before/after screenshots with captions and no personal data. No new live calls solely for decorative UI. Baseline build/lint/format/tests pass or documented pre-existing blockers remain unchanged.

## 6. Phase 02 — Agent workspace and human handoff

**Objective:** turn the chatbot into a usable support workflow; implement the minimum necessary human operations, not a CRM.

- Introduce additive, reversible migrations for tickets, assignment, notes, status history and feedback; use existing ownership, retention and locking patterns. Define customer/agent permissions on server; use isolated demo workspace and explicit fictional roles. Browser-selected role alone never grants access to private data. If public demonstration offers both roles, use an isolated sandbox per demo session and no cross-session access.
- Ticket lifecycle: open → queued → assigned/in progress → resolved → reopened; define allowed transitions and concurrent update/version checks. Add priority/reason, created/updated timestamps and resolution outcome. No invented SLA guarantees; if showing timers, define simulated targets and clock.
- Handoff triggered by unsupported policy, repeated failure, customer request or approved escalation rules. Create idempotent ticket and structured handoff: issue, verified status (no credentials), evidence IDs, attempted steps, unresolved questions and reason. Ticket remains accessible to customer.
- Three-column inbox on desktop: queue/filter list, conversation, customer context/evidence panel; mobile stacked navigation. Agent internal notes stay invisible to customers. Agent can edit/approve suggested reply; customer-facing messages labeled human/AI. AI cannot impersonate human or send autonomous replies after takeover.
- Define takeover/return-to-AI transitions, prevent concurrent competing replies, track resolution and reopening. Seed realistic cases including disputed refund and unknown documentation.

**Exit:** end-to-end customer-to-agent-to-resolution flow, role isolation tests, concurrency/idempotency tests, customer tracking, note privacy, no unauthorized tool actions. Demo mode clearly indicates simulated human support.

## 7. Phase 03 — Observability and safe replay

**Objective:** establish evidence infrastructure before analytics and experiments.

- Extend existing inspector/event log rather than create parallel truth. Add versioned event schema with trace/run/session IDs, parent span IDs, event type, start/end durations, retrieval/source identifiers, decisions, policy/authorization results, provider status, token usage if available and sanitized outcome. Use monotonic timing for durations; wall-clock timestamps for ordering/display. Separate estimated from provider-reported usage.
- Trace UI: searchable scoped runs, waterfall, evidence and tool-step panels, error filters, status and latency distributions, copyable sanitized trace ID. No private chain-of-thought or raw credentials. Do not expose operational traces from other sessions.
- Recorded replay is read-only: render immutable ordered events with play/pause/seek; never call Gemini or re-execute tools. A separate explicit sandbox reproduction action uses fresh fixture state and clearly labeled new run IDs.
- Add bounded pagination, indexes, retention and export of sanitized JSON/CSV summaries. Keep existing 7-day maximum retention and session expiry; synthetic long-term benchmark artifacts contain no private logs. Use structured logs or lightweight OpenTelemetry only if useful without extra hosted collector.
- Record fault scenarios: quota exhausted, provider timeout, database error, SSE reconnect, voice interruption, lost action response. Expose actionable error classes and demonstrate safe reconciliation.

**Exit:** trace one grounded answer, one action, one escalation and one failed/recovered request; replay triggers zero provider/tool execution; redaction/isolation tests and timing sanity tests pass; event overhead measured and bounded.

## 8. Phase 04 — Evaluation Lab and reproducible benchmark

**Objective:** establish a scientific baseline and compare methods before changing runtime decisions.

### Dataset and protocol

- Preserve the existing 50-case development suite. Build versioned synthetic benchmark with target 150–250 distinct labeled cases, starting with a smaller validated set if necessary. Cover supported questions, paraphrases, multi-intent, ambiguity, unanswerable queries, policy conflicts/effective dates, unauthorized requests, prompt injection, and expected escalations. Include expected evidence IDs, decision, constraints and expected final state where applicable.
- Split by scenario family/template (not random paraphrase rows) into development, calibration and held-out test. Freeze test manifest/hash before tuning. Human review a representative sample and record reviewer identity/role and disagreements; if only author review is available, state that clearly. Never claim independent benchmarking from synthetic same-author data. Avoid test leakage through prompt examples or training.
- Compare current hybrid baseline with keyword-only (existing PostgreSQL search, or real BM25 separately if implemented), vector-only, hybrid RRF and optional lightweight reranking/query rewriting. Keep dataset, policy snapshot, candidate count, model/version, seed and config comparable. Distinguish retrieval-only tests from generated-answer tests. Cache eligible embeddings locally by version/hash; respect provider terms and quota. Mock outcomes validate plumbing, not model quality.
- Metrics: Recall@k, MRR/nDCG where labels permit, citation correctness, grounded answer accuracy, abstention precision/recall, unsafe action count, final-state success, latency p50/p95 and provider requests/tokens. Define denominators, exclusions and timeout handling; report sample sizes and bootstrap intervals where appropriate, paired comparisons and limitations. No LLM-as-judge as sole authority; deterministic checks plus reviewed rubric for open text.
- Build reproducible CLI under `scripts/flagship/` or existing convention; outputs versioned manifest, per-case JSONL, aggregate JSON/CSV, config, seed, commit, corpus version, provider mode and errors. Local execution by default; hosted UI reads compact artifact. Keep large raw outputs out of git.

### UI

Evaluation runs list, baseline vs candidate comparison, metric definitions, per-case drill-down, error taxonomy, filters, confidence intervals where meaningful, artifact export. Visually differentiate mock/fixture, real model and historical runs.

**Exit:** reproducible baseline and at least one controlled retrieval comparison; deterministic evaluation rerun identical for fixture mode; held-out set untouched until final comparison; report actual findings even if candidate loses. Do not require a predetermined improvement to fabricate success.

## 9. Phase 05 — Calibrated uncertainty and selective escalation

**Objective:** answer only when evidence supports it; quantify trade-offs rather than display arbitrary confidence.

- Extract non-sensitive features from existing gates: retrieval score/rank gap, lexical coverage, intent coverage, source conflict flags, citation validation outcome and query characteristics. Treat deterministic access, policy and authorization gates as hard vetoes, independent of model score.
- Compare existing heuristic with simple logistic regression or isotonic calibration when sample size supports it. Define target explicitly (e.g., correct grounded answer on eligible query); train on development, calibrate/select threshold on calibration split, evaluate once on held-out. Do not use features unavailable at decision time or labels as features.
- Implement four outcomes: answer, ask clarification, abstain, escalate. Expose reasons such as missing evidence/conflict rather than unsupported probabilities. Start in shadow mode; enable candidate only after reviewed test results show acceptable risk/coverage trade-off. Fall back to existing safe rules if unavailable or out of distribution.
- Report Brier score, calibration plot, ECE with bin counts/limitations, risk–coverage curve, escalation rate, incorrect-answer rate and hard policy violations. Compare at matched coverage or risk. If dataset is too small, report exploratory results and retain heuristics; do not display calibrated percentages.
- Integrate agent queue and trace reason codes; never allow confidence to waive identity, confirmation or citation checks.

**Exit:** documented threshold selection, held-out evaluation, shadow comparison, hard-gate tests, safe fallback and no fabricated confidence UI. Release candidate only with explicit review of trade-offs.

## 10. Phase 06 — Digital Twin and multi-turn reliability

**Objective:** simulate realistic customer journeys and verify state changes rather than just answer text.

- Version scenario definitions: initial account snapshot, user goal, scripted user state machine, permitted actions, expected final state, prohibited changes, maximum turns, seed and evaluation rubric. Use isolated disposable fixture state; never mutate live demo sessions or real accounts.
- Include eligible/ineligible refunds, duplicate confirmation, interrupted conversation, ambiguous requests, multi-issue customers, expired verification, policy conflict, escalation, unavailable provider and replay/reconnect. Use deterministic scripted users by default; optional model-driven users require explicit free quota budget and separate results.
- Drive the real orchestration path using injected providers/clock and isolated persistence where feasible; do not substitute a toy agent and claim end-to-end reliability. Distinguish pure unit, integration and actual live-model tests. Bound turns, time, concurrency and API reservations.
- Score final database state, correct receipt counts, task completion, prohibited actions, policy compliance, escalation success and repeated-run consistency. For k repeated independent runs, report all-runs success (pass^k) with exact definition and sample size; do not imply equivalence to official benchmark scores.
- UI scenario browser, timeline, expected vs actual state diff, run comparison, failure playback and export. Keep execution local; public demo shows seeded or imported results.

**Exit:** at least 12 diverse working scenario families with deterministic replay and failure cases; repeat-run results, state invariants, no live mutation, documented reproducibility and quota controls.

## 11. Phase 07 — Knowledge Gap Intelligence

**Objective:** discover actionable documentation deficiencies from unresolved conversations.

- Consume only scoped, sanitized unresolved query summaries and outcome reason codes from trace/ticket events; exclude authentication tokens, private notes and personal data. For durable demos use synthetic records. Distinguish missing knowledge, retrieval failure, contradictory/outdated knowledge, unsupported intent, permission denial and provider outage; not all unanswered queries are gaps.
- Establish TF-IDF/cosine baseline and compare existing embeddings with bounded clustering (e.g., agglomerative or DBSCAN, depending on data size). Normalize text, deduplicate near duplicates, handle noise/singletons, record algorithm parameters and stable cluster identifiers. Avoid heavy hosted training; run analysis locally or tiny bounded batches.
- Rank candidate gaps by frequency, severity, recency and evidence quality; show count/time window, representative sanitized queries, closest existing sources, reason and suggested next action. Human can merge, dismiss, mark addressed or draft a proposed article. Never publish automatically; drafts require explicit policy review, version/effective-date/permission validation and evaluation gate.
- Synthetic benchmark with known gap labels, distractors and paraphrases. Report cluster purity or pairwise precision/recall (define metrics), gap detection precision/recall, noise rate, false positives and examples. Compare baseline vs candidate, including failure cases.
- UI knowledge gaps queue, cluster detail, source comparison and review history. Link approved candidate to a versioned fixture knowledge change and evaluation run.

**Exit:** demonstrate a recurring missing-topic cluster, a false-positive dismissal and reviewed draft; prove source permissions and canonical citation checks remain intact; report quantitative results and limitations. No automatic knowledge edits.

## 12. Phase 08 — Incident Intelligence

**Objective:** detect emerging product problems, distinguish them from ordinary support demand, and close the loop with verified notices.

- Generate seeded timestamped synthetic ticket streams with seasonal/diurnal baseline, product releases, outages, ordinary demand spikes, noise and known incident intervals. Clearly label simulation; do not claim real customer incidents.
- Implement interpretable rolling count/rate baseline (e.g., EWMA or robust rolling median/MAD), minimum volume threshold, persistence/cooldown and semantic grouping. Handle zero variance, missing windows and low-volume categories. Normalize for overall traffic when useful. Compare against simple fixed-threshold detector.
- Create suspected incident with time window, affected feature, evidence references, severity suggestion and possible release correlation explicitly labeled non-causal. Human triages, merges, verifies or dismisses; only approved incident notice may influence future responses, respecting policy and access. Do not auto-publish or auto-assign causal blame.
- UI incident overview, time series baseline/observed, alert timeline, related tickets and verification history. Link a verified incident to agent context and customer-facing status notice.
- Evaluate event-level precision/recall with predefined match window, false alerts per simulated day, detection delay and robustness under changing traffic. Report seeds and scenario assumptions.

**Exit:** detect seeded incident, reject ordinary spike, handle low-volume/noisy case, demonstrate human verification → approved notice → relevant support response; no false claim of causality or real outage.

## 13. Phase 09 — Closed-loop integration, security and flagship release

**Objective:** make all selected features tell one coherent story and prove they work within the budget.

- Connect ticket outcomes to traces, lab case creation, knowledge/incident recommendations, human review and versioned candidate release. Use explicit candidate IDs, provenance and rollback; no self-modifying autonomous production agent. Release gates include hard invariants (zero unauthorized/duplicate actions in defined tests, no citation/access bypass), baseline regression checks and reviewed research trade-offs; report finite test coverage, not absolute security.
- Add a reviewed publication workflow for a bounded fixture corpus change: candidate → validate schema/version/access → local evaluation → approval → existing atomic ingestion path → verify → rollback via prior version. Never publish into deployed database without explicit approval.
- Extend security tests for cross-session access, role escalation, indirect prompt injection, malicious document text, XSS in messages/Markdown, duplicate/expired confirmation and replay action prevention. Test CSRF/origin controls, rate limits and resource caps. Treat retrieved content as untrusted data. Sanitize rendered content and exports. Use dependency audit and document findings; do not blindly upgrade incompatible packages.
- Test quota exhaustion, provider failure, database timeout, cold start UX, reconnect, concurrent mutations, voice teardown and retention. Do not run uncontrolled load tests on free hosted service. Profile local RSS/CPU, payload sizes, database growth and UI performance with hardware/configuration stated; do not claim production capacity without measurement.
- Add CI for build, lint, format, unit tests and fixture-only smoke checks where free repository allowance permits; no secret-dependent CI by default. Verify accessible UI manually and automatically. Add seeded public demo walkthrough, reset path and clear live/simulated boundaries.
- Produce concise README with screenshots, architecture diagram, setup, demo modes, safety constraints, measured experiment table, known limitations and links to research report. Add reproducibility guide, dataset card, model/decision card, threat model, benchmark artifacts and a short demo script. Include third-party notices and license decision for own code (ask owner before applying a license).

**Exit:** all feasible acceptance checks executed and recorded; no regressions in protected workflows; public-ready build with $0 configuration, offline demo, honest benchmark report and end-to-end walkthrough. Deployment/push only with explicit approval.

## 14. Flagship demonstration (final acceptance journey)

1. Open premium customer portal in fixture mode; ask an eligible refund question and inspect versioned evidence.
2. Confirm a simulated action; retry/reconnect and verify exactly one receipt.
3. Ask an unsupported question; see reasoned abstention and create an escalation.
4. Open agent workspace, review the handoff, resolve or reopen ticket without leaking private notes.
5. Open trace, inspect decision, replay without side effects.
6. View repeated unresolved queries grouped into a knowledge gap; review a draft improvement.
7. Open Evaluation Lab, compare baseline/candidate on frozen data; inspect one failure and selective risk curve.
8. Run or view Digital Twin scenario results with expected vs actual state.
9. Inspect seeded incident spike, verify a notice and see it inform subsequent support interaction.
10. Show approved candidate evaluated and released (fixture only), then rollback demonstration; no external action or cost.

## 15. Prioritized delivery and definition of done

| Phase | Priority | Dependency | Output |
|---|---|---|---|
| 00 | P0 | Existing repo | Baseline and protected contracts |
| 01 | P0 | 00 | Premium UI, fixture demo |
| 02 | P0 | 01 | Agent workspace/handoff |
| 03 | P0 | 02 | Trace/replay and event contracts |
| 04 | P0 | 03 | Reproducible evaluation lab |
| 05 | P1 | 04,02 | Selective uncertainty decision |
| 06 | P1 | 04,03 | Digital Twin reliability tests |
| 07 | P1 | 02–04 | Knowledge-gap ML and review |
| 08 | P1 | 02,03,07 | Incident intelligence |
| 09 | P0 release | All selected | Closed loop, hardening, portfolio |

If time or resources become restrictive, release a coherent milestone after phase 04 with phases 05–08 explicitly pending; do not ship half-built menus as features. Prefer demonstrable depth to broad scope. No calendar estimates are mandated; Codex should size each phase after inspecting code.

## 16. Research and design reference starting points

Use these public references as inspiration and verify current details before adopting libraries or provider limits. They are not dependencies, endorsements or claims of feature parity.

- Intercom Fin: https://fin.ai/ — AI support operations, knowledge improvement, evaluation and handoff.
- Zendesk AI: https://www.zendesk.com/ai/ — agent escalation and support operations.
- Chatwoot: https://github.com/chatwoot/chatwoot — inbox and human support workflows.
- τ-bench: https://arxiv.org/abs/2406.12045 — multi-turn tool-agent-user interaction and reliability evaluation.
- OWASP GenAI security: https://genai.owasp.org/llm-top-10/ — threat categories and test design.
- Langfuse: https://langfuse.com/docs — trace and evaluation UX concepts; no hosted dependency required.
- Linear: https://linear.app/ — visual restraint and interaction design inspiration.
- Provider limits: https://render.com/docs/free ; https://supabase.com/pricing ; https://ai.google.dev/gemini-api/docs/rate-limits ; https://ai.google.dev/gemini-api/docs/pricing . Verify actual account settings and current terms before use.

## 17. Initial prompt to paste into Codex

> Act as the senior full-stack, AI/ML and reliability engineer responsible for evolving the existing SupportLoop repository. Read this entire specification and the current repo, including all handoff and architecture documents. Work incrementally, preserve all current functionality/security invariants, and incur zero additional cost. Start with Phase 00 only: inspect the code and environment, establish a reproducible baseline, identify risks and produce the minimal plan for Phase 01. Do not rewrite the application, enable billing, push, deploy, or modify live data. After Phase 00, report actual commands/results, blockers and the Phase 01 implementation proposal, then stop for my approval. When I approve a phase, implement it with tests, documentation and acceptance gates before moving on. Treat design quality and research integrity as first-class requirements. Never present synthetic metrics as real or claim unsupported performance. Keep the public demo functional within free quotas and my M2 8 GB environment.

### Subsequent phase prompt

> Execute Phase NN from `SupportLoop_Flagship_Roadmap.md`. First read the latest repository status/handoff, verify prerequisites and inspect existing implementations. Implement only the approved phase, including tests, migration safety, UI states and documentation. Run relevant checks, report actual results and limitations, update phase status, and stop at the acceptance boundary. If blocked, preserve working functionality and explain the smallest safe resolution. Do not expand scope or incur cost.

## 18. Assumptions and verification limitations

This plan uses the previously inspected README, architecture and repository structure, plus the eight upgrades selected in the prior discussion. It has not been validated by executing the current repository or inspecting its latest uncommitted state. Exact file locations, schemas, packages, provider quotas and live deployment capacity must be verified in Phase 00. The scope deliberately includes minimal human handoff and cross-cutting security/resilience because the selected workspaces require them; it excludes standalone major feature expansions. All numerical dataset sizes are proposed targets, not measured results. No code or remote repository was modified by preparing this plan.
