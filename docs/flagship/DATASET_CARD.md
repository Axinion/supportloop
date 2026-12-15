# Flagship data and provenance

All durable public data is synthetic. No operational conversation, customer identity, private note, credential or raw microphone recording is included.

| Artifact | Provenance / allowed interpretation |
| --- | --- |
| 96 cases / 31 families | [Evaluation dataset card](evaluation/DATASET_CARD.md); family splits 48 development / 24 calibration / 24 test. Same-author labels; human review pending. Frozen historical data remains unchanged. |
| Twin 16 families / 48 executions | Real local orchestration/SQL with controlled providers. Three fresh executions are not independent stochastic pass^k. |
| Gaps 35 summaries / 34 deduplicated | Authored reason/cluster labels. Mixed backup/audit cluster and false-positive refund cluster remain visible; no independent ML generalization. |
| Incidents 216 feature-hour windows / one outage | Seed 1729, three simulated days, diurnal traffic, ordinary spike and drift; feature taxonomy, not semantic inference. See Phase 08 for metric matching/denominators. |
| Phase 09 owned journey | Actual local controlled run → missing-evidence ticket → scoped recording → proposed backup case. Public artifact contains only synthetic run/ticket IDs and an authored non-sensitive query; no owner/session ID or transcript. Explicit topic link to existing gap, not a recomputed cluster or new held-out result. |
| Phase 09 release receipt | Actual local SQL publication/verification/restoration inside a forced-rollback transaction. Public clarification document, fixed synthetic basis vector, hash/evaluation/approval binding. Simulated approval, not independent human policy review. |

The new case remains a proposal outside the frozen benchmark, preventing silent label/test leakage. Browser review stores only fixed fixture IDs and stages in sessionStorage; messages remain in memory. Reset clears the candidate/notice store; reloading clears practice messages. Tab duplication can copy an initial browser store and is not security isolation. Runtime data retains existing server expiry/retention.

Reproduction instructions and hashes are in [REPRODUCIBILITY.md](REPRODUCIBILITY.md). No result establishes real-model accuracy, causal diagnosis, customer behavior or production capacity.
