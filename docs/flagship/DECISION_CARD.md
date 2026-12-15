# Decision and model card

SupportLoop combines deterministic policy/access/action guards with the existing Gemini adapter and local Vosk/eSpeak speech path. This phase does not train, calibrate or invoke a model. Public demonstrations use fixed synthetic text or imported controlled-run artifacts.

The runtime remains governed by canonical version/date/tier checks, intent coverage, identity, exact confirmation and atomic receipts. The Phase 05 exploratory shadow policy found no qualifying cutoff; it remains disabled. There is no calibrated confidence percentage. Provider failure and missing evidence preserve the existing safe fallback and human-handoff rules.

The incident baseline is median/MAD on per-feature error rates with explicit taxonomy and fixed count control; no learned semantic grouping or causal attribution. Gap grouping uses sparse TF-IDF, not semantic embeddings. The release candidate only clarifies that backup duration is undefined; it grants no new benefit or action permission. Its canonical/schema/rollback smoke gate is not model-quality evaluation.

Human labels and independent evaluation remain pending. See [research report](evaluation/RESEARCH_REPORT.md), [dataset card](DATASET_CARD.md), [Phase 05](phase-05.md), [incident limitations](phase-08.md) and [threat model](THREAT_MODEL.md). The tested [framework/tooling update](phase-09-hardening.md) clears the earlier local advisory blocker; remaining human/container/hosted validation and deployment approval still apply. Existing physical microphone accuracy, sustained hosted capacity and current live quota were not retested.
