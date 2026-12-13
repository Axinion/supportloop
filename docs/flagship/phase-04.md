# Phase 04 — Evaluation Lab and reproducible benchmark

Approved December 12, 2026, America/Chicago. Work on `codex/phase-04-evaluation` preserves all uncommitted earlier phases. Stop before Phase 05. No deployment, push, billing change or live provider execution.

## Planned change list and acceptance

- Preserve the historical 50-case suite and vectors unchanged. Author a smaller, explicitly synthetic family-split benchmark; freeze held-out cases before executing any methods, with a review pack and honest author/reviewer provenance.
- Use corpus-only sparse TF-IDF/cosine as a tiny deterministic lexical-vector control, compare keyword-only and fixed RRF under identical candidate/access/date gates. Where the disposable local DB is available, use the existing PostgreSQL English `ts_rank_cd` keyword scoring. Do not represent TF-IDF or synthetic local vectors as Gemini embeddings or independent model-quality evidence; real semantic hybrid reproduction remains unavailable without document embeddings.
- Add a reproducible bounded sequential CLI and versioned manifest, case JSONL, metrics/config/seed/hash artifacts, separate measured timing, paired family-bootstrap intervals and failure taxonomy. Report losses as well as gains. Keep deterministic core artifacts reproducible and timing outside equality checks.
- Build an offline, read-only Evaluation workspace with run/config comparison, metric definitions/denominators, split/category/error filters, per-case expected/actual ranks and exports. Use imported compact artifacts only; no hosted evaluation service, browser-side inference or hidden model call.
- Run meaningful metric/split/leakage/access/provenance/determinism tests, protected API/corpus checks, direct build/types/format and browser controls/mobile/keyboard review. Run serially under the existing resource guard, stop services in cleanup, and record stopped checks as incomplete.

No application package or migration is planned. Runtime retrieval/decision policies, exact confirmations, session permissions, traces and existing transports remain unchanged. Human dataset review is a separate explicit owner review; agent authoring and automated checks are never called independent human review.

## Result at the owner-review boundary

Implementation and automated checks are ready for review. The new Evaluation Lab is a read-only offline route, `/?workspace=evaluation`, with measured local results, comparison/configuration selection, split/category/error/search filters, 12-row paging, exact expected/actual evidence, ranked-source drilldown, metric definitions, paired intervals and JSON/CSV exports. Historical results have their own provenance panel and are never mixed into the new experiment's denominator. A 16-case human review pack is downloadable.

The benchmark contains **96 synthetic cases in 31 families**, with 48 development, 24 calibration and 24 held-out cases. The held-out comparison is **16/24 for keyword, TF-IDF and RRF**; no held-out case-success gain is claimed. All 124 Python tests (107 prior plus 17 evaluation checks) pass, including the real read-only PostgreSQL scorer-equivalence test. The final browser review passes 41 assertions with 11 fresh screenshots. TypeScript, direct Vite build, formatting, immutable/additive contracts, existing digital guards and five resource-guard tests pass.

**Human label review remains pending**, and the new experiment does not measure real Gemini document embeddings. Agent authoring/automated validation is not human or independent research review. The implemented lexical controls provide a reproducible baseline and controlled comparison; a fresh production semantic-hybrid benchmark remains unmeasured without a version-matched document/query embedding cache. No quota is consumed to fill that gap. Review these limits before accepting Phase 04 or starting Phase 05. No runtime policy or candidate has been deployed.

## Research protocol and actual findings

[Dataset card](evaluation/DATASET_CARD.md), [research report](evaluation/RESEARCH_REPORT.md), [frozen cases](evaluation/cases-v1.json), [family/hash freeze](evaluation/freeze-v1.json) and [pending human review pack](evaluation/review-v1.json) document provenance and limitations. The dataset target was deliberately reduced from the roadmap's proposed 150–250 to an initial reviewable 96; expansion requires a new version, not redundant paraphrases to inflate the count.

The methods share the 24-chunk canonical corpus, permission/date/current-version filters and eight-candidate budget. Native PostgreSQL English OR-query `ts_rank_cd` supplies the keyword baseline. Corpus-only sparse TF-IDF/cosine supplies a small lexical-vector control, and fixed RRF uses constant 60. The original `needs_policy`/`decide` gate remains unchanged. A real database test compares benchmark lexical scores with runtime search values under a read-only transaction. TF-IDF is not called Gemini, semantic understanding or BM25. The portable raw-token fixture backend is separate from the native PostgreSQL report.

| Held-out configuration | Decision + evidence | Recall@5 | MRR@8 | nDCG@5 |
| --- | --- | --- | --- | --- |
| PostgreSQL keyword | 16/24 | 1.0000 | 0.9524 | 0.9468 |
| TF-IDF cosine | 16/24 | 0.9762 | 0.9762 | 0.9569 |
| Hybrid RRF lexical control | 16/24 | 1.0000 | 0.9524 | 0.9519 |

Retrieval metrics use the 21 held-out cases with expected evidence; case success uses all 24. RRF and keyword have identical held-out pass/fail results: paired delta 0 pp, observed family-bootstrap interval [0, 0] over eight families/500 seeded resamples. This small correlated synthetic sample does not establish equivalence or independent generalization. TF-IDF changes which cases fail, increasing abstentions; the full paired interval is in the artifact. Overall descriptive totals are 70/96 keyword, 59/96 TF-IDF, 71/96 RRF; the extra RRF success is in development and is not marketed as a held-out gain.

The visible failures show why retrieval recall is insufficient: the existing intent gate can withhold a retrieved answer, choose a public precedence passage when a restricted passage is expected, or return one passage for a multi-intent label requiring two. Frozen labels can also warrant human disagreement. No failed case was relabeled to improve results. Generated-answer accuracy, unsafe-action count, end-to-end task success and token usage remain unavailable. Only the provider-free runner's actual zero dispatch behavior is reported as zero.

## Reproduction, storage and migration review

No new package, model download, API route or database migration was added. All **27 Phase 03 runtime/schema assets** remain byte-identical (15 server modules, ten migrations, two generated API files), in addition to the original 22 immutable baseline assets. Historical corpus/cases/vectors/results remain unchanged. `check-evaluation.py` verifies frozen hashes, public artifact bounds, explicit unavailable fields, source binding, private-passage exclusion and historical provenance. The existing local test wrapper gained an optional unprivileged port override, preserving its default: an unrelated pre-existing server occupied 48240, so final tests used 48241 and left that server untouched.

The sequential CLI lives in `scripts/flagship/evaluation/` and never executes a provider or account action. Native scoring permits only the disposable loopback database, uses verified TLS and a repeatable-read/read-only transaction with a three-second statement timeout, checks all canonical corpus checksums and rolls back/closes. The wrapper stops Postgres in `finally`. It does not publish or replace embeddings. TF-IDF fits 24 documents once with standard-library sparse dictionaries; there is no training service or heavy model.

From the repo root, with the existing isolated toolchain and [RAM guard](low-memory.md):

```sh
# Fresh output directories only; preserve existing evidence.
.venv/bin/python scripts/flagship/low-memory.py .local/phase04-new-memory.json .venv/bin/python scripts/flagship/evaluation/local_experiment.py .local/phase04-new
# Publish deterministic aggregate JSON/CSV + provenance manifest, without rescoring:
.venv/bin/python scripts/flagship/evaluation/publish.py --run .local/phase04-new/final.json --output .local/phase04-new-summary
```

For a database-free pipeline fixture, run `run.py freeze --output <fresh-dir>`, then `run.py run --stage development`, `--stage calibration`, and `--stage final` with that same `--output`. Its backend is explicitly token overlap, not native PostgreSQL. `reproduce.py` records accepted native/portable byte equality for this workspace; its outputs are new directories and cannot overwrite evidence. The exported protocol includes config, seed, corpus/dataset/source hashes, backend version, baseline HEAD and uncommitted-source disclosure. Per-case JSONL/CSV and aggregate JSON/CSV are checked in with a versioned manifest. Timings are kept separately, so deterministic core equality does not falsely require identical timing samples.

The client lazily imports one report below 1 MiB as raw JSON with an explicit TypeScript interface and renders at most 12 cases / eight ranks per configuration. Existing customer/voice transports are untouched. It makes no API request, performs no browser inference and exports only synthetic case metadata and bounded outcomes. Restricted policy text, real sessions, private notes and hidden reasoning never enter the client report. The new UI does not expose global operational data.

## Verification and retained failures

[Evidence manifest](evidence/phase-04/verification.json) and [browser captions](evidence/phase-04/BROWSER_REVIEW.md) pin artifacts and source hashes. Earlier phase evidence is preserved.

| Check | Final observed result | Scope |
| --- | --- | --- |
| Complete Python suite | **124/124**, 26.148 seconds | Real isolated DB + one HTTP worker; 107 prior plus 17 new evaluation contracts; controlled providers/synthetic integration vectors |
| New research-contract tests | **17** | Family/hash isolation, known ranking math/multi-relevance, undefined denominators, sparse normalization/OOV, date/access/version filtering, stable ties/RRF, single-channel gates, forged canonical citation, positive runtime decision/date normalization, abstention/unmeasured fields, paired cluster resampling, CSV injection, SQL parameterization, real scorer equality/read-only mode, deterministic development CLI |
| Experiment reproduction | Passed | Native development/calibration/final JSON cores byte-identical across runs; full portable fixture core byte-identical; timing excluded |
| Published summaries | Passed | Aggregate JSON/CSV and versioned manifest byte-identical across publication; no rescoring |
| Browser review | **41 assertions / 11 screenshots** | Actual frozen build + measured artifact; navigation, lazy route, filters/paging, expected/actual detail, downloads, empty state, focus/Escape, historical separation, all target widths and themes, mobile scrolling; zero API/external requests/exceptions |
| TypeScript / Vite | Passed serially | Main JS 369.89 kB / 113.86 kB gzip; lazy Lab JS 345.17 kB / 29.81 kB gzip; CSS 66.17 kB / 12.63 kB gzip. These sizes are not runtime capacity |
| Format / lint / contracts | Passed | Frontend/fixture Prettier, Ruff across current/historical script paths, `git diff --check`, existing additive API guard and new research artifact guard |
| Existing small guards | Passed | Five memory-guard tests; audio, voice/API recovery, metadata history; 16 offline Python cases are also included in the full-suite denominator |
| Cleanup | Passed | Task-owned API on 48241 and local Postgres stopped; browser/context/static fixture server closed; no permanent preview started |

No prior browser result is relabeled as a fresh check. To limit RAM, this phase used its targeted Lab browser review, full backend regressions and byte-protected existing transports; it did not rerun every earlier browser suite. The Lab navigation check starts in the existing offline customer workspace.

Retained non-passing attempts:

- The original evaluator v1 incorrectly compared ISO citation dates to Python dates and treated runtime `grounded` as a different outcome from label `answer`. That invalid output is preserved, not cited as model/retrieval performance. Positive controls now cover both normalization boundaries; the corrected protocol changes no labels, scorer settings or runtime policy. Repeating the same frozen holdout after fixing an evaluator defect is explicitly disclosed, so no pristine once-only/blind-test claim is made.
- The first full-suite harness could not bind occupied 48240; no tests ran. The port override allowed one isolated worker on 48241. No pre-existing process was killed.
- Conservative RAM checks refused or stopped individual attempts when reported system headroom fell below 35%, even though the task's RSS was below its cutoff. Those exits are incomplete resource-gated jobs, not passes. Accepted jobs and measurements use distinct filenames.
- Browser review found mobile document overflow from the visually hidden table header's absolute positioning outside its scroller. A positioned scroll container fixed the root cause; no blanket clipping was added. Frame-ready capture and dialog spacing were then reviewed, including mobile case detail/export. The final screenshot set is fresh and passing.

## RAM outcome and remaining review gates

Checks ran serially at nice 15 with one worker and no subagents. Default conservative limits remain a sampled 512 MiB job ceiling / 192 MiB Node heap / 35% reported headroom floor. The previously owner-approved moderate profile was used explicitly for single build/browser jobs (sampled 1 GiB ceiling / 256 MiB Node heap / 20% floor), retaining critical/unknown-pressure stops. No defaults were weakened.

| Accepted job | Sampled process-tree peak | Minimum reported headroom |
| --- | --- | --- |
| Corrected experiment | 112 MiB | 45% |
| Native + fixture reproduction | 135 MiB | 54% |
| Final 124-test job | 248 MiB | 41% |
| Final type-check | 368 MiB | 35% |
| Final direct build | 368 MiB | 31% |
| Final 41-assertion browser review | 753 MiB | 28% |

The largest observed sampled job across all attempts was about **770 MiB**. These are one-second sampled child-tree RSS values plus this repository's local DB, not total Mac RAM, compressed/graphics memory, hard limits or desktop-FPS guarantees. Background user applications are excluded and never killed by name. All services launched by this phase are stopped; the pre-existing 48240 server is left untouched. No heavy model, collector or permanent dev server was introduced.

Remaining: owner review of labels and disagreements; real semantic document/query embedding provenance and model-quality evaluation; physical microphone/acoustics and sustained hosted capacity. Do not infer those from the new controlled results. No commit, push, deployment, billing change or connected-production mutation occurred.

**Stop before Phase 05.** After accepting Phase 04 and reviewing labels, the next phase should define an eligible grounded-answer target, start with shadow-only uncertainty features, fit only development data, select thresholds only on calibration and evaluate a newly governed holdout without tuning. With this small correlated dataset, retain heuristics if calibration evidence is inadequate and do not display invented confidence percentages. Identity, permission, citation and exact-action-confirmation vetoes remain absolute requirements.
