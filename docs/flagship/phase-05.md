# Phase 05 — selective uncertainty (shadow only)

Approved December 12, 2026. Preserve uncommitted earlier phases. No model call, deployment, new dependency or production mutation.

Plan: implement a bounded four-outcome shadow policy with hard vetoes, extract only decision-time lexical/rank features, compare unchanged heuristic with a calibration-selected selective rule, report empirical risk/coverage and reason mappings. Do not fit or display calibrated probabilities on 48 development / 24 calibration cases with unreviewed labels. Keep production heuristics unchanged. Run sequential resource-guarded checks, record limitations and stop before Phase 06.

## Outcome — review-ready shadow implementation, no candidate release

The existing Evaluation Lab now contains a read-only selective-escalation assessment, expandable empirical calibration risk/coverage table and downloadable report. `supportloop/uncertainty.py` defines answer, ask clarification, abstain and escalate outcomes, with canonical/access vetoes before score-based selection. Conflict and provider-failure reasons map to existing ticket categories; the offline report creates no ticket, operational trace or account action. Existing execution paths, exact confirmations and policies are unchanged. There is no runtime candidate switch or hidden model call.

Features use query/evidence token overlap, normalized top-two rank gap, query size and candidate count. Expected labels and eventual correctness are excluded from feature extraction. The correctness field is used only as the evaluation target: exact Phase 04 decision/evidence correctness among existing RRF answer-eligible cases. This is not generated-answer correctness. Access/canonical validity are hard vetoes; a score cannot authorize an action. Missing/OOD features fall back to the original heuristic after vetoes. Invalid nonfinite/out-of-range inputs are rejected.

Selection uses a fixed lexical-coverage cutoff grid 0–1 in steps of 0.1. Only calibration chooses a threshold: maximize answered coverage with observed error <=10% and at least three answers. **No threshold qualified.** Candidate threshold and test candidate evaluation remain null, and release is disabled. The baseline and empirical threshold curves are retained; no favorable result is required or fabricated. Test curves reuse the already inspected Phase 04 split descriptively, not as an untouched or independent evaluation. No setting was tuned from them.

No logistic/isotonic model was fitted: only 48 development and 24 calibration cases, correlated families, unreviewed labels, lexical-control embeddings and a previously exposed holdout cannot support a release-quality probability claim. Brier, ECE and calibration plot are explicitly unavailable, not zero. The risk/coverage table reports empirical labeled errors, not calibrated confidence. A fresh governed holdout and reviewed labels remain required before claiming calibrated generalization. This follows the roadmap's small-data fallback: retain heuristics rather than display unsupported percentages.

## Validation and RAM

- Full isolated regression: **133/133** in 26.191 seconds (124 prior plus nine shadow-policy tests). One test worker on 48241; local API/database stopped afterward.
- New checks cover veto precedence at high scores, conflict/provider escalation, clarification preservation, selective answering, missing/OOD fallback, invalid numbers, unavailable policy abstention, decision-time-only feature inputs and empty/OOV evidence.
- Browser: **44 assertions**, 11 screenshots of the current build; zero API/external requests or exceptions. Includes actual shadow JSON export, null probability metrics, disabled release and expanded mobile curve containment. One browser/context/page, closed in cleanup.
- TypeScript, direct Vite build, Ruff/format, unchanged API/evaluation contracts and whitespace checks pass. Two independently emitted shadow reports are byte-identical. No new dependency or migration.
- Final full-suite sampled peak: 257 MiB; final browser: 767 MiB, at least 28% reported headroom, no critical-pressure event or guard cutoff. Jobs ran serially using existing conservative/moderate profiles; sampled RSS is not total RAM or a hard/FPS guarantee. No new permanent preview was left running; pre-existing services were left untouched.

[Evidence and source manifest](evidence/phase-05/verification.json), [shadow report and empirical curves](evidence/phase-05/shadow.json), [browser report](evidence/phase-05/browser/report.json).

## Remaining gates and handoff

This is an offline shadow implementation, not live uncertainty instrumentation, independent calibration or a released model. Operational ticket/trace reason writes are deliberately absent while no candidate qualifies. Human label review, real semantic-vector evaluation, fresh held-out validation and acceptable risk/coverage remain open research/release gates. Do not mark them passed or infer that phase approval is a human annotation review.

**Stop before Phase 06 for owner review.** Retain existing runtime heuristics. No deployment, push, billing change or provider quota was used. Phase 06 should use bounded deterministic scenario drivers and existing isolated state, with real-model/task claims separate from offline controls.
