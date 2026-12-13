# Phase 07 — Knowledge Gap Intelligence

Approved December 13, 2026; branch `codex/phase-07-knowledge-gaps`. Existing uncommitted work and evidence preserved. No publication, deployment, push, billing or live-provider execution.

## Implementation and safeguards

The Evaluation Lab now has a synthetic knowledge-gap review queue, cluster detail, closest public-source comparison, local merge/dismiss/address/draft controls, bounded review history and proposal/report exports. Review state and per-cluster drafts live only in memory; export retains them. Merging invalidates the target's prior review. Draft edits invalidate simulated review. No operational ticket/session/trace is imported or mutated.

The versioned input is [records-v1.json](gaps/records-v1.json): 35 authored summaries, 34 after exact/near deduplication, 12 topic/reason families. Only an exact field allowlist with `synthetic=true` is accepted. Authentication material, private notes and operational payload fields are not supported. Missing evidence, retrieval failure, permission denial, provider outage, unsupported intent, policy conflict and outdated evidence are distinct reason codes. Only missing-evidence records enter the missing-topic candidate queue; the reason is a signal, not a learned diagnosis. Conflicting/outdated evidence is not silently treated as a missing topic.

`scripts/flagship/gap-intelligence.py` normalizes lowercase ASCII tokens, deduplicates Jaccard overlap >=0.9 and computes sparse TF-IDF/cosine. It compares deterministic greedy single-link and greedy complete-link threshold grouping at a fixed 0.22 cutoff; this is not full hierarchical agglomeration. Input is sorted by record ID; cluster references hash sorted member IDs. They are stable for identical membership, not eternal topic identities across new data. Singletons remain visible for weak-evidence/noise review. Maximum input is 200 records. There is no model download, new dependency or hosted analytics service.

Priority sums `severity × evidence_quality × 0.8^age_days`, using the explicit synthetic November 28 clock and November 21–28 window. Counts use unique summaries; raw duplicate count remains available. Closest sources use lexical TF-IDF against the 20 canonical current **public** fixture sources. Source drawers resolve only within that public allowlist. Restricted passages, source permissions and canonical citation behavior remain protected. After a local merge, original offline priorities/source suggestions are labeled as unrecomputed rather than presented as a new analysis.

## Measured comparison and limitations

| Metric | Single-link baseline | Complete-link control |
| --- | --- | --- |
| Gap precision | 13/16 = 0.8125 | 13/16 = 0.8125 |
| Gap recall | 13/13 = 1.0000 | 13/13 = 1.0000 |
| Pairwise precision | 9/57 = 0.1579 | 9/12 = 0.7500 |
| Pairwise recall | 9/15 = 0.6000 | 9/15 = 0.6000 |
| Singleton cluster rate | 1/4 = 0.2500 | 1/7 = 0.1429 |

Gap precision/recall use deduplicated record labels; pair metrics consider only unique missing-evidence candidate records, with same author-labeled topic as the positive pair relation. Noncandidate true negatives do not inflate pair precision. Singleton rate is singleton clusters divided by all clusters. These are exploratory same-agent synthetic labels on one small dataset, with no held-out or independent human-review claim. No threshold was tuned after reading these scores.

Both methods flag the three known refund-window summaries as false positives: existing documentation makes those retrieval/reason-code problems, not missing knowledge. The browser test dismisses a purely false-positive refund cluster. Complete-link has fewer mixed predicted pairs but still merges some unrelated summaries; its higher pair precision does not improve detection precision or prove semantic understanding. Actual missing-topic examples include SAML setup, backup retention, audit-log exports and webhook retry documentation. A singleton invoice-footer query is retained without strong-recurrence claims.

A true existing-embedding comparison remains unavailable: no matching semantic query/document embedding cache was imported and no provider quota was consumed. The UI/report explicitly call this a lexical clustering comparison, not Gemini embeddings, independent gap-detection accuracy or a deployed classifier. Contradiction/outdated-policy diagnosis and live trace ingestion are not claimed by this fixture analysis.

## Review and release boundary

Merge, dismissal, addressed status and draft review are explicitly local **simulated** actions. Automated browser interaction is not human policy approval. The exported fixture proposal includes ID/version/effective dates/access tier, proposed text, review history and the actual baseline evaluation artifact ID. Candidate-specific evaluation ID remains null and the evaluation gate remains pending; `approved_for_publication=false` is invariant. No Publish/ingestion endpoint exists. An actual reviewed knowledge change needs human policy validation, canonical schema/date/tier checks and candidate-specific regression before the later approved release workflow. No existing policy was modified.

Human review of this new benchmark/draft remains pending. The UI demonstrates a simulated reviewed draft without inventing a real reviewer or a passed candidate evaluation. This is the review boundary, not approval to publish. Earlier Phase 04/05 label/calibration/semantic gates remain pending.

## Verification and RAM

- **144/144 Python tests**, 26.296 seconds: 137 prior plus seven taxonomy, dedup, label-leakage, order stability, false-positive/singleton, field-privacy and public-source tests.
- **55 browser assertions / 13 screenshots** on the actual build, including inherited Lab/Twin checks and new source comparison, false-positive dismissal, guarded draft review/export, addressed state, merge/review invalidation and zero review API/external requests. The mobile review screenshot was visually inspected.
- Analysis outputs reproduce byte-for-byte across two executions; source/input hashes and denominator counts are recorded. TypeScript, direct Vite build, Prettier, Ruff/format, whitespace and both protected-contract guards pass. No backend route, production module, migration, runtime decision or dependency change.
- All jobs are serial/nice 15 with existing memory guards. The conservative profile refused the initial analysis for insufficient global headroom; the previously approved moderate profile completed it. Its short command's sampled RSS misses the peak; `getrusage` reports about 18 MiB single-child RSS, so the tiny instantaneous sample is not advertised as total usage. Full suite sampled about 237 MiB; final browser about 821 MiB, minimum reported headroom 28%, no critical-pressure event. These are sampled task measurements, not total RAM, hard limits or FPS guarantees.
- Local test API/database and the single browser/context/static server are stopped in cleanup. No permanent preview was started, and pre-existing user services are untouched.

Reproduce under the resource guard with a fresh output file:

```sh
.venv/bin/python scripts/flagship/low-memory.py .local/gap-memory.json .venv/bin/python scripts/flagship/gap-intelligence.py .local/gap-report-new.json
```

[Evidence manifest](evidence/phase-07/verification.json), [comparison artifact](evidence/phase-07/gaps-final.json), [browser checks](evidence/phase-07/browser/report.json). **Stop before Phase 08 for owner approval.** Incident Intelligence should distinguish seeded incidents from ordinary demand and avoid unreviewed notices or causal claims.
