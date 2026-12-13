# Evaluation Lab browser review

Actual built React UI + imported local PostgreSQL retrieval/control artifact, with synthetic agent-authored labels and pending human review. One Chrome browser, one context and one page; no API/database. No external/model request or browser exception. Final report: [41 assertions](browser-reviewed/report.json); [RAM report](browser-reviewed-memory.json): 752.5 MiB sampled tree, minimum reported headroom 28%, warning but no critical pressure/guard stop, 6.195 seconds. Browser and static server close in `finally`.

| Screenshot | Scope |
| --- | --- |
| [1440 light](browser-reviewed/evaluation-1440-light.png) | Configuration list, paired baseline/candidate metrics, visible denominator/review status and case filters. |
| [1440 dark](browser-reviewed/evaluation-1440-dark.png) | Same measured results with semantic dark tokens; no generated metrics. |
| [1024 light](browser-reviewed/evaluation-1024-light.png) / [dark](browser-reviewed/evaluation-1024-dark.png) | Responsive intermediate layout, bounded cards and scrolling table. |
| [768 light](browser-reviewed/evaluation-768-light.png) / [dark](browser-reviewed/evaluation-768-dark.png) | Configuration choices adapt above the comparison; exports remain scroll-reachable. |
| [375 light](browser-reviewed/evaluation-375-light.png) / [dark](browser-reviewed/evaluation-375-dark.png) | No document horizontal overflow; cards stack in two columns; full report scrolls independently. |
| [Desktop failure](browser-reviewed/evaluation-case-desktop.png) | Expected answer withheld despite top-ranked relevant source; real failure remains visible. Canonical/effective/access scope and method-specific ranks are explicit. |
| [Mobile filtered cases](browser-reviewed/evaluation-mobile-cases-dark.png) | Actual permission filter, CSV control, bounded case table and honest pending-review scope. Table scrolls horizontally inside its container. |
| [Mobile case detail](browser-reviewed/evaluation-mobile-case-dark.png) | Recorded expected/released evidence mismatch, readable stacked context and ranked sources. Export is vertically scroll-reachable; Escape restores focus. |

Checks cover entry from the original fixture workspace, lazy Lab route, measured artifact values, explicit synthetic/pending-review provenance, method/split selection, paging, real failure/category/search filters, empty state/reset, two rank lists, case JSON/whole-experiment JSON/filtered CSV exports, denominator/unmeasured definitions, repeated-holdout/invalid-evaluator disclosure, historical separation, all four widths/themes, focus restoration and mobile scroll reachability. The report records zero API/external requests. UI checks do not provide independent label review or real semantic-model evaluation.

Manual review inspected final desktop light, desktop failure detail, 375 light, mobile filtered dark and mobile case detail. An initial mobile overflow issue was fixed by containing the visually hidden table header in its positioned scroller. Earlier failed diagnostics remain separate. Two animation frames after font readiness avoid capturing a stale compositor tile after viewport resize; screenshots are not edited or generated. Dialog padding was corrected before the final accepted run.

Previous [Phase 03 screenshots](../phase-03/BROWSER_REVIEW.md) remain preserved. There was no Evaluation Lab before Phase 04; no fake before-view is supplied. No permanent preview is left running on this Mac.
