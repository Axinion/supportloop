# Reproduce the local flagship checkpoint

Use Node 24.11.1 and Python 3.11. The tested machine is a MacBook Pro M2, 8 GB RAM. No Docker stack, GPU, new model, paid service or provider call is required for offline UI checks. Hosted performance is unmeasured.

## Offline UI and guards

```sh
npm ci
python3 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: -r apps/api/requirements-tooling.txt
.venv/bin/python -m pip install -r apps/api/requirements-dev.txt
# Use the existing serial guard on macOS; one job at a time:
SUPPORTLOOP_MEMORY_PROFILE=moderate .venv/bin/python scripts/flagship/low-memory.py .local/types-memory.json node node_modules/typescript/bin/tsc --noEmit -p apps/web/tsconfig.json
SUPPORTLOOP_MEMORY_PROFILE=moderate .venv/bin/python scripts/flagship/low-memory.py .local/build-memory.json node node_modules/vite/bin/vite.js build apps/web --config apps/web/vite.config.ts
.venv/bin/python scripts/flagship/check-baseline.py
.venv/bin/python scripts/flagship/check-ui-contracts.py
.venv/bin/python scripts/flagship/check-evaluation.py
.venv/bin/python scripts/flagship/check-release.py
node --experimental-vm-modules scripts/flagship/test-fixture-loop.mjs
SUPPORTLOOP_MEMORY_PROFILE=moderate .venv/bin/python scripts/flagship/low-memory.py .local/browser-memory.json node scripts/flagship/phase-09-browser.mjs .local/browser-review
```

Chrome must already be installed; set `BASELINE_CHROME` if using a different executable path. The browser script uses the built UI, one context/page and a loopback static server, then closes both in finally. Do not leave a preview running or run it alongside a DB suite. Conservative defaults remain unchanged; the explicit moderate profile uses a 1 GiB sampled ceiling, 256 MiB Node old heap and 20% reported headroom floor. See [resource limitations](low-memory.md). `npm run dev` provides the manual UI at `/?mode=fixture`; stop it when finished.

The [manual-only CI workflow](../../.github/workflows/fixture-checks.yml) runs the offline checks without secrets or database access. It uses official Actions pinned to tag-resolved hashes, read-only permissions and no persisted checkout credentials. Public repository visibility and the standard public-runner free policy were verified December 16. The prior workflow has failed validation records; the repaired local workflow has not been dispatched. Obtain approval before pushing these fixes or dispatching against the selected remote ref. The opt-in Linux job adds no cache/artifact/image upload. It does not deploy or grant approval. Local macOS memory-pressure tooling is intentionally not used on the Linux runner.

## Real local API/SQL regression and rollback

First provision the already-documented [isolated PostgreSQL/speech prerequisites](local-integration.md). The harness refuses non-loopback/other database targets and removes real provider credentials. It uses a single local API worker. No destructive reset of a connected/shared database is allowed.

```sh
SUPPORTLOOP_MEMORY_PROFILE=moderate SUPPORTLOOP_TEST_PORT=48241 .venv/bin/python scripts/flagship/low-memory.py .local/full-memory.json .venv/bin/python scripts/flagship/local-check.py .venv/bin/python -m unittest discover -s apps/api/tests -v
SUPPORTLOOP_MEMORY_PROFILE=moderate SUPPORTLOOP_TEST_PORT=48241 .venv/bin/python scripts/flagship/low-memory.py .local/release-memory.json .venv/bin/python scripts/flagship/local-check.py .venv/bin/python scripts/flagship/fixture-release.py .local/release-new.json --approve-fixture
```

Use a fresh output name. The explicit flag records a **simulated fixture approval**, not a real reviewer. The existing publish function replaces the corpus inside a forced-rollback transaction; canonical verification and restoration are checked, then all DB changes are rolled back again. The failure-injection test verifies restoration after a post-ingest exception. This is a transactional rehearsal, not a committed release/pointer swap or production deployment.

Two rehearsals have the same protocol/candidate/evaluation/receipt content after excluding `database_bytes_before`, an observational field. The public artifact excludes that changing field. Recorded journey run/ticket UUIDs are intentionally fresh each full test; compare its fixed case/decision/reason/link rather than UUID bytes. Never regenerate or relabel historical held-out metrics as a new independent test.

## Advisory audit and artifacts

```sh
npm audit --json
.venv/bin/python scripts/flagship/audit-python.py .local/python-audit.json
```

These use public package advisory APIs and do not update packages. Python audit sends only installed names/versions; failed lookups remain incomplete. Audit results change over time. The initial findings and their tested remediation are preserved in the [threat model](THREAT_MODEL.md); the current local audit reports zero known findings. Zero findings do not prove security. Exit codes are 0 clean, 1 findings, 2 incomplete.

Phase evidence records source/artifact hashes, actual commands/logs, initial failed checks, test counts, screenshots and sampled memory. Existing protected dependency and runtime files remain unchanged, except the exact reviewed dependency/Docker/schema-hook deltas in the [hardening follow-up](phase-09-hardening.md). Full Linux image/speech validation, live quotas, hosted cold start/capacity and human research/policy review remain pending. Do not push, publish or deploy based solely on fixture approval.


## Security follow-up commands

```sh
.venv/bin/python -m pip check
.venv/bin/python scripts/flagship/test-audit.py
SUPPORTLOOP_MEMORY_PROFILE=moderate SUPPORTLOOP_TEST_PORT=48241 .venv/bin/python scripts/flagship/low-memory.py .local/hardening-browser-memory.json .venv/bin/python scripts/flagship/local-check.py node scripts/flagship/hardening-browser.mjs .local/hardening-browser
```

The real API browser smoke uses one page/context and refuses any origin except the disposable loopback port48241. It runs separately from all other heavy checks and closes services afterward. No shared hosted database, model provider or production service is touched. The original 85-check public fixture walkthrough remains its earlier Phase 09 checkpoint, not newly rerun model evidence. Starlette emits a TestClient deprecation warning for the still-supported existing HTTPX adapter; HTTPX2 was not added solely to silence it.


## Container-input and human-review preflight

```sh
.venv/bin/python scripts/flagship/check-container-inputs.py .local/container-inputs.json
.venv/bin/python scripts/flagship/test-container-inputs.py
.venv/bin/python scripts/flagship/review-pack.py --check docs/flagship/review
.venv/bin/python scripts/flagship/test-review-pack.py
```

The context checker handles only this repo’s pinned restricted pattern/COPY syntax, walks actual disk entries with excluded directories pruned, and rejects unsupported syntax/symlinks. It verifies secret/build/evidence probes and that the review JSON is the only docs file included. It does not parse every Docker feature or establish that a Linux image builds. `.dockerignore` parent exceptions are deliberately ordered and pinned by the protected-contract guard.

The human pack generator refuses to overwrite an existing folder. Use `review-pack.py --create FRESH_FOLDER` only to generate a new version; do not overwrite completed human decisions. `--check` verifies source/pack hashes and metadata, not actual reviewer independence or approval. Current 18 entries remain pending. Keep reviewer name/role/date and reasoned verdicts for human review; changes to frozen labels require versioning and a new protocol, not silent retuning.

After explicit approval to commit/push and dispatch, the existing registered workflow can be selected by branch using `gh workflow run fixture-checks.yml --repo Axinion/supportloop --ref APPROVED_BRANCH -f linux_container=true`. Verify current public visibility/free policy first. No merge/deployment is part of that job. Container build is capped by a 25-minute job, followed by a 90-second offline smoke with 384 MiB/one CPU/read-only root and no network. Logs remain native CI logs; no upload/cache step is configured. Do not mark this gate passed until the actual run succeeds and its commit/platform/results are recorded. Full OS vulnerability and hosted-capacity validation are separate.
