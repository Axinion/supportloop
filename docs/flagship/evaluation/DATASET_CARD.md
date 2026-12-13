# LoopDesk policy controls v1 — dataset card

Created December 12, 2026, America/Chicago. This is a small synthetic retrieval/release dataset, authored and labeled by the Codex agent. It is not independent human evaluation, real customer data or a task-completion benchmark. Human review remains **pending**; no reviewer identity, agreement or adjudication score is invented. [Review pack](review-v1.json) contains 16 representative development/calibration cases with null reviewer/disagreement fields.

## Composition and freeze

[cases-v1.json](cases-v1.json) has 96 cases / 31 scenario families: 48 development cases in 15 families, 24 calibration cases in eight families, and 24 held-out cases in eight families. Three query variants generally share a family; verified and public scheduled-export variants stay in the same family. The 96-case initial version favors a reviewable small set over reaching the roadmap's proposed 150–250 target with redundant paraphrases. Expansion needs a new version and review.

Families cover billing/refund rules, exact confirmation, account checks, tier/identity permissions, public and restricted exports, negotiated policy precedence, conflicting cancellation evidence, effective dates, escalation, lookup failures, fictional money, reset isolation, crypto policy, unknown/out-of-domain topics, prompt injection, ambiguity and multiple intents. Cases carry synthetic query, allowed tiers, fixture date, expected source IDs, expected normalized decision and hard constraints. No case authorizes an account action. Expected multi-intent evidence may contain two IDs even though the current runtime emits one passage; that limitation is retained as a failure, not relabeled away.

[freeze-v1.json](freeze-v1.json) pins dataset/corpus SHA-256 and the canonical test-subset SHA before scoring. Family assignment uses sorted SHA-256 of `supportloop-04-1729:<family>`, with seed 1729. No family crosses splits. The policy corpus remains the original 24 chunks and the fixture date remains November 28, 2026, except an explicit October 31 pre-effective-date family. The historical 50-case files, vectors and results remain byte-identical and are not mixed into these denominators.

## What held out means here

The test split was withheld from the new scoring workflow until its final comparison. It is **not** independent of the existing runtime: those heuristics were already developed on the same policy corpus and related historical cases. Labels are agent-authored. No method/threshold was tuned on this dataset; keyword scoring, TF-IDF formula, RRF constant 60 and the existing runtime gate were fixed in a source-hashed protocol before development scoring.

The first final evaluation exposed two evaluator implementation defects: it compared ISO citation dates with Python dates and failed to normalize runtime `grounded` to dataset `answer`. That output is invalid and preserved separately. A positive-control regression was added; a new source-hashed protocol reran the same unchanged cases/configuration, then another execution verified byte reproducibility. Thus the held-out cases were executed repeatedly, with this defect/correction disclosed; no pristine once-only or blind-test claim is made. No post-test parameter tuning or favorable-result target was introduced.

## Scope, review and publication

Expected source IDs encode a reviewer hypothesis, not unquestionable ground truth. Reviewers may disagree about scope, safe public fallback, multi-intent completeness or escalation/clarification distinctions. Record disagreements, author/reviewer roles and resulting version changes rather than editing the frozen v1 files. Before calibration or runtime policy changes, review the pack and create a new version if labels need correction.

The client report includes source IDs/versions/rank scores and fictional case text only. Restricted canonical policy passages, credentials, session transcripts, ticket notes and operational traces are excluded. Public artifacts include explicit synthetic-label and pending-review provenance. No raw microphone data, private user data or external model output is used.

Claims supported: reproducibility of these frozen retrieval controls; observed retrieval ranks and deterministic release behavior on these labels. Unsupported: real model accuracy, independent generalization, end-to-end account success, unsafe-action rate, speech quality, calibrated confidence or production capacity.
