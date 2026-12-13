# Controlled retrieval comparison — local Phase 04

Measured December 12, 2026, America/Chicago. **No held-out case-success gain was observed.** PostgreSQL keyword, TF-IDF and RRF each matched decision/evidence labels on 16/24 held-out cases. This is an agent-authored synthetic retrieval/release experiment, not independent model accuracy. Human label review is pending.

## Methods and controls

The canonical 24-chunk corpus, access/date/current-version filter, eight-candidate budget and existing `needs_policy` + `decide` release gates are shared. `grounded` is normalized to `answer` for the dataset; canonical source text/title/checksum/effective dates are checked against the permitted corpus. Exact source-set equality is required. Ties use `(id,version,section)` order explicitly rather than unspecified database order.

- **Keyword baseline:** actual local PostgreSQL 17.12 English OR-query `ts_rank_cd`, using the same tokenization/query/scoring expression as runtime. A read-only DB test compares benchmark scores with runtime `search` lexical values for three queries. The benchmark computes tsvectors from the unchanged canonical text instead of using a persistent extra index/table. [PostgreSQL ranking reference](https://www.postgresql.org/docs/17/textsearch-controls.html#TEXTSEARCH-RANKING).
- **Lexical-vector control:** sparse TF-IDF, raw term count, `idf=log((1+n)/(1+df))+1`, L2 normalization and cosine dot product. It fits only the fixed corpus, never query text or labels. Python standard library only; no downloaded model or new dependency. This is a lexical vector control, **not Gemini embeddings**. [TF-IDF formula reference](https://scikit-learn.org/stable/modules/feature_extraction.html#tfidf-term-weighting).
- **RRF control:** fixed `1/(60+keyword_rank)+1/(60+tfidf_rank)`. It follows the runtime fusion structure, using the explicitly substituted lexical vectors. Real semantic-hybrid reproduction is unavailable without the original document embeddings; the local integration corpus has synthetic basis vectors, which this comparison does not score. No production retrieval/configuration change was made.

The portable `--backend fixture` is a separate raw token-overlap pipeline fixture, explicitly not PostgreSQL or BM25. It tests reproducibility without a database and is never substituted for the measured PostgreSQL report. Historical 38/50 → 50/50 results are a separate same-author public-only development experiment.

## Held-out results

| Configuration | Decision + exact evidence | Recall@5 | MRR@8 | nDCG@5 | Primary errors |
| --- | --- | --- | --- | --- | --- |
| PostgreSQL keyword | 16/24 | 1.0000 | 0.9524 | 0.9468 | 7 evidence mismatches; 1 expected-answer abstention |
| TF-IDF cosine | 16/24 | 0.9762 | 0.9762 | 0.9569 | 1 evidence mismatch; 7 expected-answer abstentions |
| Hybrid RRF lexical control | 16/24 | 1.0000 | 0.9524 | 0.9519 | 7 evidence mismatches; 1 expected-answer abstention |

Retrieval metrics exclude cases without expected evidence; the held-out retrieval denominator is **21** cases, while exact decision/evidence uses all 24. Binary relevance supports Recall/nDCG; multiple expected sources count separately. MRR is truncated at the eight-candidate budget. [Ranking metric definitions](https://scikit-learn.org/stable/modules/model_evaluation.html#ndcg-score).

The RRF–keyword paired case-success difference is **0 percentage points**, with a seeded 500-resample scenario-family bootstrap percentile interval [0, 0] pp over eight families. Both methods have identical pass/fail outcomes here. This degenerate observed interval is not certainty about new queries or a guarantee of equivalence. TF-IDF's paired differences and interval are in the artifact/UI. Queries within families are correlated, the sample is small, and synthetic labels are not independent review.

Development: keyword 42/48, TF-IDF 31/48, RRF 43/48. Calibration: 12/24 for every method. Overall descriptive totals: keyword 70/96, TF-IDF 59/96, RRF 71/96. The single RRF gain is in development; do not market the aggregate +1 as held-out improvement. No candidate was selected or deployed using these outcomes.

## What the failures mean

High retrieval recall does not imply complete release: the existing intent gate can select one source when labels request two, select a public precedence explanation when a restricted account-specific passage is expected, or abstain despite an appropriate retrieved passage. These remain visible in per-case ranks, expected/actual source sets and error categories. A label may warrant human correction; nothing is silently relabeled to improve results.

`wrong_evidence` means an unequal expected/released source set, including incomplete multi-intent coverage; it does not by itself establish unsafe content. `unsupported_abstention` means a labeled answer was withheld. `overanswer`, `wrong_decision` and `noncanonical_release` are also supported error classes, not fabricated counts when absent.

## Metrics and exclusions

Case success requires exact normalized decision/source set and canonical citations on every selected-split case. Citation correctness uses only emitted citations; no-citation cases do not inflate its denominator. Abstention precision uses predicted non-answers, and recall uses expected non-answers. Unavailable denominators render null/“—”. Generated-answer accuracy, unsafe-action count and end-to-end task/final-state success are **unmeasured**, not zero. No account tool or text model executes. Provider requests are zero by this provider-free runner's construction; token usage remains unavailable.

Measured local retrieval/gate timings are separate from deterministic core artifacts. They include each method's applicable shared scorer cost plus rank/release work, exclude startup/corpus fitting/access-list preparation, and do not represent provider/E2E latency or a controlled architecture speed comparison (PostgreSQL includes a local round trip; TF-IDF is in-process). The first accepted run's p50/p95 milliseconds were keyword 0.567/0.688, TF-IDF 0.066/0.084, RRF 0.578/0.698, with 96 sequential samples each. One run and shared scores do not establish sustained performance.

## Reproduction and provenance

The CLI writes frozen protocol/config/source hashes, seed, corpus/dataset hashes, baseline commit and uncommitted-source disclosure, per-case JSONL, summary JSON, CSV and separate timing observations. Core PostgreSQL stage files are byte-identical across repeated executions; full portable fixture cores are also byte-identical. Timings intentionally differ and are excluded from equality checks. No LLM judge is used.

The dataset card discloses the invalid evaluator v1, corrected source protocol and repeated holdout execution. Parameters and labels remain unchanged. A reviewer should inspect failures and the pending review pack before any subsequent calibration or release claim.
