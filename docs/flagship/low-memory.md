# Low-memory flagship workflow

The owner reported desktop slowdowns on the M2 / 8 GB Mac. Use serial checks and leave no test services running. Do not start concurrent browser suites, dev server, build, local API and database. Do not close unrelated user applications.

From the repo root, prefer direct Node commands over nested npm workspace wrappers:

```sh
# If using the checkout's ignored pinned Node installation:
export PATH="$PWD/.local/toolchain/node_modules/.bin:$PATH"
.venv/bin/python scripts/flagship/low-memory.py .local/check-types.json node node_modules/typescript/bin/tsc --noEmit -p apps/web/tsconfig.json
.venv/bin/python scripts/flagship/low-memory.py .local/check-build.json node node_modules/vite/bin/vite.js build apps/web --config apps/web/vite.config.ts
.venv/bin/python scripts/flagship/low-memory.py .local/check-tests.json .venv/bin/python scripts/flagship/local-check.py .venv/bin/python -m unittest discover -s apps/api/tests -v
```

The database tools and speech assets from [local integration](local-integration.md) must already be installed. The test wrapper applies only local migrations, starts one loopback HTTP worker with real provider keys explicitly disabled, and stops the API/database in `finally`. Do not use production credentials or run a preview alongside it. The guard counts this repo's detached local Postgres tree as well as child RSS; it terminates only the launched job's descendants. The test wrapper performs database cleanup. No user app is matched or killed by name.

The guard defaults to a 192 MiB Node old heap, one V8/native worker and nice 15. RSS is sampled once a second with a 512 MiB cutoff, and reported system headroom must stay at least 35%; critical/unknown memory pressure refuses the job. The headroom percentage is the macOS utility's reported value, not a precise unused-RAM count. Sampled RSS omits compressed/graphics memory and can miss or detect a spike after it happens. Check the JSON report; exit 75 is an incomplete resource-gated check, never a pass. Do not silently weaken safeguards. Choose the approved profile explicitly and record its measurements.

The owner later explicitly requested **moderate RAM rather than minimum RAM** to finish browser review. The opt-in moderate profile allows a 1 GiB sampled process tree, 256 MiB Node old heap and 20% reported headroom floor, while retaining critical/unknown pressure refusal, one worker and low CPU priority. The conservative default remains 512 MiB / 192 MiB / 35%. This profile is intended for a single browser job with the database/API off, not parallel work.

After the backend suite has written sanitized recordings, run the UI harness on a frozen build:

```sh
SUPPORTLOOP_MEMORY_PROFILE=moderate .venv/bin/python scripts/flagship/low-memory.py .local/check-browser.json node scripts/flagship/phase-03-browser.mjs
```

It launches one Chrome browser/context, closes each old case page before opening another, and closes the browser/server afterward. No API/database is needed for this UI fixture check. It validates presentation/local replay wiring, not authorization. Phase 03 now passes 50 assertions with 15 screenshots: final sampled project RSS was about 816 MiB, minimum headroom 33%, with no critical-pressure event or guard stop. Earlier conservative and intermediate attempts remain recorded as stopped jobs.

The alternative `node scripts/flagship/phase-03-browser.mjs .local/phase03/manual --serve` starts only the fixture HTTP server for an existing browser; it must also run under a chosen guard and be stopped after review. It is not needed for the completed automated review.

For the existing digital client checks, run each Node script separately under the same guard; do not combine browsers in parallel. The old `npm run lint` semantics remain intact, but its nested build wrapper is less suitable for this Mac. The equivalent low-memory validation is direct TypeScript + Vite above, `.venv/bin/ruff check apps/api scripts/flagship` (plus the historical script directories from package.json), and direct Prettier `--check` on frontend source.

Do not automatically reopen a live preview at phase end. Static evidence and a documented start command preserve reviewability without leaving background RAM/CPU consumption. Measured results and remaining general limitations are in [Phase 03](phase-03.md).

## Phase 04 Evaluation Lab

The Lab is a lazy-loaded static artifact view; it performs no browser inference or API call. Its corpus-only sparse encoder handles 24 documents in a sequential local CLI. Use fresh output directories:

```sh
.venv/bin/python scripts/flagship/low-memory.py .local/evaluation-memory.json .venv/bin/python scripts/flagship/evaluation/local_experiment.py .local/evaluation-new
.venv/bin/python scripts/flagship/evaluation/publish.py --run .local/evaluation-new/final.json --output .local/evaluation-new-summary
```

The existing local full-test wrapper now accepts `SUPPORTLOOP_TEST_PORT=48241` if its default 48240 is occupied; it does not stop the pre-existing server. The test origin/base URL and log follow the selected unprivileged loopback port. Its own worker/database still stop in `finally`.

Phase 04 accepted samples: corrected experiment 112 MiB, complete 124-test job 248 MiB, type-check/direct build about 368 MiB each, final one-page browser review 753 MiB. The highest sampled job across all attempts was about 770 MiB. Conservative headroom refusals/stops are retained; builds/browser review used the previously approved moderate profile explicitly and serially. No preview was left running. A pre-existing API on 48240 was left untouched. See [Phase 04](phase-04.md) for scope and limitations; these are sampled process RSS values, not guarantees of total RAM or desktop FPS.
