# SupportLoop

SupportLoop is a support assistant for fictional LoopDesk accounts: grounded policy answers, guarded simulated account actions, human handoff, execution replay and an offline reliability lab.

[Existing hosted demo](https://supportloop-d4d1.onrender.com) · [Phase status](docs/flagship/STATUS.md) · [Architecture](docs/ARCHITECTURE.md)

**The Phase 00–09 upgrade is local; it has not been deployed. The dependency security follow-up passes; external release still requires the pending human/container/hosted validation and explicit approval.** All accounts, refunds and durable public datasets are synthetic.

## Run the offline demo

Use Node **24.11.1**:

```sh
npm ci
npm run dev
```

Open [the fixture customer workspace](http://127.0.0.1:5173/?mode=fixture) or [Evaluation Lab](http://127.0.0.1:5173/?workspace=evaluation). No Gemini key, Python server, database, microphone or new paid service is needed. Stop the dev server when finished.

The customer view uses deterministic public policy examples. The Lab reads recorded experiments, Digital Twin runs, gap/incident analyses and publication/rollback evidence. Reviewed fixed notices and one bounded candidate can inform subsequent **offline** responses in the same tab. These do not alter the deployed corpus or live conversations. Reset clears review state; practice messages reset on reload.

![Closed-loop fixture release](docs/flagship/evidence/phase-09/browser/closed-loop-release-desktop.png)

[Step-by-step walkthrough](docs/flagship/DEMO.md) · [Reproduce checks](docs/flagship/REPRODUCIBILITY.md) · [Owner review pack](docs/flagship/review/PACK.md)

## What works

- Customer: streaming chat, Stop/Retry/reconnect, versioned citations, verified account workflows and interruptible voice in configured API mode; premium responsive offline practice view.
- Agent: owned-session handoff, assignment, takeover, public replies, private notes, resolution and reopening. Browser role selection alone grants no private access.
- Engineering: scoped read-only recordings, sanitized exports, Evaluation Lab, controlled multi-turn simulations, synthetic gap review and incident verification.
- Closed loop: a real local controlled missing-evidence run produces a ticket/recording and proposed regression case; fixed fixture candidate validation, simulated approval, atomic SQL ingestion/restore rehearsal, offline activation and rollback.

```mermaid
flowchart LR
  C[Customer] --> R[Guarded runtime]
  R --> H[Human handoff]
  R --> T[Scoped recordings]
  T --> L[Local evaluation and proposed cases]
  L --> I[Gap and incident review]
  I --> G[Candidate checks and explicit approval]
  G --> F[Bounded fixture release and rollback]
```

The existing React/Vite/TypeScript + FastAPI + private PostgreSQL/pgvector architecture remains. Gemini supplies the existing configured model path; Vosk/eSpeak provide offline speech. Identity, source access, policy precedence, exact unexpired confirmation and idempotent atomic receipts remain server-owned. No LLM output or fixture approval can execute an account action. Raw microphone audio is not persisted.

For model-disabled real local handoff/SQL tests, use the [isolated integration setup](docs/flagship/local-integration.md). Live mode `/` or `/?mode=live` deliberately contacts the configured API and may use existing free quota; fixture data is not submitted to it. Do not run integration suites against the shared hosted database. Secrets belong in private server environment files, never the bundle/repository.

## Measured checkpoint

| Check / experiment | Result and limits |
| --- | --- |
| Phase 09 regression | 165 Python tests; 10 fresh real-API browser checks after the security update. Earlier Phase 09 fixture checkpoint: 85 browser / 25 defensive store assertions. Controlled/local data, not live-model accuracy. |
| Retrieval benchmark | Keyword / TF-IDF / RRF each 16/24 held-out exact decision/evidence cases. No held-out gain; 96 same-author synthetic cases, human review pending. |
| Selective policy | No qualifying cutoff; candidate disabled. No calibrated probability claim. |
| Digital Twin | 16 scripted families, 48 controlled real-orchestration executions. Repeats are not independent pass^k. |
| Incident experiment | One authored outage detected; rate detector 0 false alerts versus fixed count 2 over three simulated days. No real-world generalization or causal claim. |

[Research report](docs/flagship/evaluation/RESEARCH_REPORT.md) · [Dataset/provenance card](docs/flagship/DATASET_CARD.md) · [Decision card](docs/flagship/DECISION_CARD.md) · [Phase 09 report](docs/flagship/phase-09.md)

## Reliability, resources and release limits

On the M2/8 GB development machine, checks run serially under the [memory guard](docs/flagship/low-memory.md), with one worker, bounded Node heap and automatic test-service cleanup. Conservative defaults remain available; the explicitly selected moderate profile caps sampled project RSS at 1 GiB. Measurements exclude compressed/graphics/user-app memory and do not establish hosted capacity or desktop FPS. No heavy local model or collector is added.

The [tested security update](docs/flagship/phase-09-hardening.md) upgrades FastAPI/Starlette/python-dotenv and local packaging tools. Fresh OSV audit of 32 installed Python versions and npm lockfile audit report zero known findings; `pip check` passes. Exact guards preserve the published API and sanitized errors. This does not establish OS/container security or production capacity. See the [threat model and dependency findings](docs/flagship/THREAT_MODEL.md). Physical microphone accuracy, sustained hosted load/cold starts, independent label review and semantic calibration remain unverified. Gap/incident grouping uses explicit lexical/taxonomy controls, not learned semantic inference.

The [secret-free CI workflow](.github/workflows/fixture-checks.yml) is manual-only, gated to standard public Ubuntu runners, with an optional Linux image/offline speech job and no image/cache/artifact upload. Repository visibility/free-runner policy was verified on December 16. The local [validation fixes](docs/flagship/phase-09-validation.md) repair excluded Docker input and invalid workflow YAML; no new cloud job was triggered and an actual image pass is still pending. [Existing deployment guide](docs/phase-7/DEPLOYMENT.md) is historical configuration, not approval to deploy this upgrade. Push/deploy/billing changes require explicit authorization. No license has been assigned to project code; [third-party notices](THIRD_PARTY_NOTICES.md) remain applicable.
