# Browser acceptance is incomplete

No passing Phase 03 browser assertion count or accepted screenshots are supplied.

- One Chrome browser/context/page was attempted. The job's sampled tree was 384,432 KiB; system headroom fell to 34%, below the 35% floor, so the guard stopped it. The API/database were off.
- A read-only fixture-only server for the existing in-app browser was refused once at 33% headroom, then started at 39% and stopped when headroom fell to 33%. Navigation received connection refused; no interaction/visual pass is claimed.
- No previous-phase screenshot is relabeled as current Phase 03 evidence.

The source builds and all 107 Python tests pass, but those do not replace browser interaction/responsive/visual review. Preserve this gate and do not start Phase 04. Resume with stable spare RAM, one page, frozen build and the same memory guard; do not weaken the cutoff to obtain a pass.

Captured JSON under `recordings/` comes from controlled real-DB acceptance tests, with synthetic inputs/provider adapters and no live model quota. The UI fixture harness uses these sanitized records and no database/API; it proves presentation only when completed. SQL authorization, zero execution and unchanged receipts are covered by the real DB suite.
