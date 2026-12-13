# Phase 06 — Digital Twin and multi-turn reliability

Approved December 13, 2026, America/Chicago. Local branch `codex/phase-06-digital-twin`; preserve all earlier uncommitted work. No deployment, push, billing or live-model calls. Run jobs serially under existing RAM guards, with automatic API/database/browser cleanup.

## Change list and design

- Version scripted scenario definitions with initial snapshot source, goal, allowed/prohibited actions, expected state constraints, step/time budgets, seed and rubric.
- Reuse the real FastAPI/state-machine acceptance drivers and isolated TLS PostgreSQL. Inject existing controlled providers rather than inventing a toy agent. Two additional real API journeys cover ambiguous policy and expired verification.
- Execute 16 families three times with fresh owned sessions, verify existing driver assertions and independently check scoped SQL duplicate-refund counts; capture only sanitized HTTP method/route/status timeline metadata and final receipt counts.
- Add a read-only Digital Twin viewer to the existing Evaluation Lab: scenario/repetition selection, expected vs observed final state, local recorded-step seek and JSON export. No playback call may execute a provider, tool or API.
- Validate source/data bounds and redaction, run existing regressions/build/format and targeted browser checks; retain failures and disclose limits before stopping for review.

## Scope and integrity

`docs/flagship/twin/scenarios-v1.json` defines 16 families: exact-confirmed eligible refund/duplicate replay, Enterprise restriction, failed identity, conflicting dates, bounded read retry, persistent tool outage, expired/tampered confirmation, interrupted proposal, lost receipt response, commit-time policy ineligibility, SSE owner/reconnect, provider failure/retry, unknown documentation, multi-issue customer/agent lifecycle, expired identity challenge and ambiguous policy clarification.

Drivers are checksum-pinned existing `test_account_tools`, `test_runs`, `test_tickets` methods plus `scripts/flagship/twin/drivers.py`. Existing tests are reused explicitly, not advertised as 48 newly written independent tests. Their assertions exercise the real orchestration/commit/receipt/session paths. Initial D01–D06 facts and deliberate changes are defined by those drivers and canonical fixtures. Per-run final snapshots include receipt-kind counts, session counts and duplicate-refund count; expected action/state assertions remain in the pinned drivers. There are no real customers or funds.

Each family gets three new owner-cookie/session lifecycles, bounded to 120 HTTP calls and a checked 20-second step/observed duration budget. Existing backend limits/timeouts remain. Concurrency is one scenario at a time; existing race drivers deliberately issue two competing requests internally. The budget is not an OS hard deadline. Server-owned random UUIDs and timings are nondeterministic; immutable recording playback is deterministic. Seed 1729 identifies the fixed scripted protocol, not control over authentication randomness.

Repeated all-runs success means the fraction of families whose three fresh executions all pass. These deterministic same-code/script repetitions are **not independent stochastic trials**, do not estimate an official pass^k score, and say nothing about open-ended live model performance. The multi-issue case is a customer/agent lifecycle, not a claim of arbitrary multi-intent language understanding. The local corpus retains synthetic vectors; controlled embeddings/providers validate state machinery, not semantic/ASR quality.

Timeline export contains only sequence, HTTP method, sanitized route and HTTP status; IDs, query strings, bodies, cookies, verification codes, prompts, private notes and model reasoning are omitted. Expected rejected requests can appear as 4xx inside a passing safety scenario. This is HTTP-step playback, not a transcript or a substitute for Phase 03's richer scoped run-event replay. Simulation playback runs entirely on imported data.

## Retained initial failures

The conservative memory guard stopped the first job at 34% reported headroom (about 185 MiB task RSS); cleanup stopped the database. A moderate-profile retry found a manifest reference to a unit-only eligibility test in the wrong class; the reference was replaced with the real commit-time eligibility integration driver. The first expanded run correctly exposed a wrong driver expectation: expired verification returns HTTP 200 with unverified state, not a transport error. The security assertions remain identity=false and no actions; only the expected HTTP contract was corrected. Earlier stopped/failed results are retained under `.local/phase06`, never counted as passes. No runtime behavior was changed to make tests pass.

## Acceptance results

Final observed results and limits are recorded below after verification. Stop before Phase 07; inherited Phase 05 label/calibration/semantic-quality gates remain pending and its candidate remains disabled.

## Recorded outcome

All **48/48** controlled executions passed; **16/16** families passed all three fresh-session repetitions. There were zero duplicate refunds in the checked scoped final snapshots. That count is finite test evidence, not an absolute safety or live-model claim. The first 14-family artifact, failed expanded expired-verification assertions and resource-stopped attempt are retained separately.

The imported Lab viewer supports scenario selection, repetition comparison, expected-vs-observed state, HTTP-step seek and full sanitized export. Replaying a failed/rejected HTTP step changes only the local display. The UI explicitly distinguishes safety-test rejection from a failed journey. The browser review passes **48 assertions**, including four new checks for actual recorded steps, 16/48 export counts, non-independent repetition disclosure and zero API execution during playback; there are 12 screenshots. The mobile Twin screenshot was visually reviewed for readable state comparison and step/export reachability. Existing Lab responsive/theme/export tests remain included.

Nine earlier shadow-policy and Phase 04 research-review limits remain unchanged; no confidence candidate is enabled. Twin state-machine assertions have a different target and are not evidence that those research gates passed.

No production module, API route, migration, provider configuration or dependency changed. Existing real-orchestration drivers are reused transparently, with source hashes, goals and limited snapshots. The full scenario/driver/fixture/runner hashes are recorded in the phase evidence. The new record validator checks manifest/driver binding, 16×3 complete runs, elapsed/step bounds, stripped IDs and duplicate-refund counts. Source fixtures are fictional and operational records are deleted by the existing test teardown.

RAM: the accepted 48-execution job sampled about 250 MiB, at least 34% reported headroom. The final browser job sampled about 786 MiB, at least 28% headroom, then closed browser/context/server. Jobs are serial, nice 15, one scenario worker; internal two-request race tests remain deliberately bounded. The conservative guard initially stopped a job; the previously approved moderate profile was selected explicitly for accepted work. No memory defaults were weakened or user apps killed. RSS samples omit compressed/graphics/user-app memory and are not a hard ceiling or FPS guarantee. No new permanent preview is left running.

Reproduce with a fresh output file using the existing isolated local prerequisites:

```sh
SUPPORTLOOP_MEMORY_PROFILE=moderate SUPPORTLOOP_TEST_PORT=48241 .venv/bin/python scripts/flagship/low-memory.py .local/twin-job-memory.json .venv/bin/python scripts/flagship/local-check.py .venv/bin/python scripts/flagship/twin/run.py .local/twin-new.json
```

The wrapper shadows provider credentials, uses loopback-only TLS PostgreSQL, starts one local worker and stops API/database in `finally`. Never substitute production credentials. Existing test drivers may deliberately exercise simulated failures/concurrent requests; do not run them against a shared demo. No event bodies or hidden reasoning are exported. No live-model or acoustic score is claimed. Timings and UUIDs are not byte-reproducible; replay of the saved sanitized metadata is side-effect-free.

[Evidence](evidence/phase-06/verification.json), [recorded runs](evidence/phase-06/twin-complete.json), [browser assertions](evidence/phase-06/browser/report.json). **Stop before Phase 07 for owner approval.** Knowledge-gap analysis should distinguish missing evidence from retrieval/permission/provider failures and use sanitized synthetic records, with human review before any knowledge publication.

Final complete regression: **137/137 Python tests**, 26.290 seconds, including four new published-record/provenance checks. TypeScript, direct Vite build, frontend Prettier, Ruff/format, whitespace and both protected-contract guards pass. Final cleanup verified local Postgres stopped and test port 48241 closed; no permanent preview was started.
