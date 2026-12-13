# Phase 08 — Incident Intelligence

December 13, 2026, America/Chicago. Local branch `codex/phase-08-incidents`; baseline HEAD `248720e0ef6bdff2c813588dc29f9893fcb21b06`. Phase 00–08 changes are uncommitted. Ready for owner review as a **local synthetic demonstration**, with the scope limitations below. Stop before Phase 09.

## Implementation and acceptance approach

Build on the existing Evaluation Lab: add a bounded standard-library ticket generator/detector, a frozen public artifact, regression tests and an interactive incident review panel. No dependency, migration, backend route or production runtime change is needed. Acceptance checks cover the seeded outage, ordinary traffic spike, missing/low-volume/zero-variance windows, reproducibility, event matching and explicit notice approval/revocation. Preserve protected runtime/schema/citation contracts and run the existing full Python suite, types/build and targeted browser regression serially under the memory guard.

## Data and detector

`scripts/flagship/incident-intelligence.py` generates seed 1729, 72 hourly windows starting November 21, 2026 UTC, across exports/login/low_volume (216 feature windows). Total ticket volume is aggregate synthetic input; individual synthetic error tickets provide evidence IDs. This is not a full individual non-error ticket stream. Diurnal sinusoidal demand and bounded random noise are combined with an eightfold ordinary demand spike at hours 30–33 and 1.4× traffic drift after hour 54. Exports has a single authored outage at hours 40–45. Hour 19 is missing for each feature; low-volume inputs exercise suppression. A fixture release at hour 39 is temporal proximity only, never causal evidence.

The rate detector uses the previous 12 valid observations, rolling median + max(0.03, 6×MAD), minimum volume 30, minimum errors 6, two consecutive elevated windows and six-hour cooldown. Missing windows reset persistence and are skipped rather than zero-imputed. Baselines are updated from past observed rates, including elevated observations. Fixed-count comparison uses the same warmup, volume/error minimum, persistence and cooldown, but only the count threshold. Explicit feature taxonomy groups tickets; learned semantic clustering is **not implemented**. Three days demonstrate diurnal behavior, not weekly seasonality.

Event matching is chronological, same-feature, one-to-one, from truth start through truth end + three hours; duplicate alerts become false positives. Precision uses alert count, recall uses truth-event count, false alerts/day divides by three simulated days, delay is alert hour minus truth start. Precision with no alerts is undefined.

| Method | True / false alerts | Precision | Recall | False alerts/day | Delay |
| --- | --- | --- | --- | --- | --- |
| Fixed count | 1 / 2 | 1/3 | 1/1 | 2/3 | 1 simulated hour |
| Rolling rate | 1 / 0 | 1/1 | 1/1 | 0/3 | 1 simulated hour |

These are descriptive results for one deliberately authored incident, not real-world accuracy or independent generalization. Tests with seeds 1, 42 and 1729 exercise the same structural generator; they are not held-out scenarios. Truth labels are not detector inputs. No probability calibration or confidence percentage is claimed; plot percentages are observed error rates.

## Review and response preview

The existing Lab includes a suspected-alert queue, feature/error-rate chart, baseline/threshold, 72-window detail table, representative ticket IDs, explicitly non-causal release proximity and bounded verification history. Fixed/rate observations of the same incident are labeled as detector observations, not independent outages. Mobile tables scroll within their container.

Triage precedes simulated verification. Approval additionally requires an explicit checkbox. The fixed public-tier notice is bound to the selected feature and alert hour through alert+6; the agent context/customer-response preview requires verified status, explicit approval, a finite hour within that window and an exact-word feature match. Otherwise it withholds the notice. Dismissal revokes approval; merge is limited to the same feature within three hours and invalidates both source and target approvals. Export states synthetic provenance, public scope and zero operational writes. Existing policy/permission/refund/exact-confirmation requirements remain authoritative.

All review state is in memory and resets on reload. **No real human review, durable publication, live agent context or customer conversation integration is implemented or claimed.** The verification → approved notice → relevant support response acceptance journey is demonstrated only inside this local synthetic preview. Actual cross-workspace integration and durable reviewed provenance remain Phase 09 work. Severity is only “review suggested,” not a learned severity estimate. Human approval is still pending.

## Validation and resources

- Full isolated Python suite: **152/152**, including eight new incident tests; suite output reports 26.385 seconds. Tests use one API worker and local PostgreSQL, not a live provider.
- Targeted browser regression: **66 assertions / 14 screenshots**, including prior Lab/Twin/gap controls, gated approval, feature/time relevance, revocation, merge, export, accessible chart and mobile overflow; zero API/external requests. One browser/context/page, closed in finally. Captured mobile timeline inspected visually.
- TypeScript and Vite production build pass. Prettier for changed UI/artifact/browser files and Ruff checks pass. Protected evaluation contract checks preserve 27 Phase 03 runtime/schema assets; UI contracts preserve 22 immutable baseline assets and 20 canonical public fixture sources. `git diff --check` passes.
- Two independently generated reports are byte-identical; the formatted public fixture is structurally equal. Source/artifact SHA-256 hashes and logs are in [evidence](evidence/phase-08/verification.json).
- Serial nice-15 jobs, one worker, no subagents or heavy models. Explicit moderate guard: 1 GiB sampled process-tree ceiling, Node old heap 256 MiB, 20% reported headroom floor, critical/unknown-pressure stop. Full suite sampled 254880 KiB (~249 MiB); final browser 826368 KiB (~807 MiB), minimum reported headroom 29%, no guard stop. Pressure warning was present. Sampling excludes compressed/graphics/user-app memory and is not a hard OS limit or sustained-capacity claim. The very short generator's 240 KiB tree sample undercaptures its lifetime; single-child peak was 18080 KiB, so do not interpret the sample as total memory consumption.
- Task-owned database/API/browser/preview services are stopped; pre-existing unrelated port 48240 service was not modified. No push, deploy, billing, model request, new dependency or connected-production mutation.

## Handoff / Phase 09 proposal

Owner review is the next gate. Semantic grouping, independent labels/scenario validation and live notice integration remain explicit limitations. Earlier Phase 05 release remains disabled; human label/semantic-calibration gates are not waived.

After approval, Phase 09 should connect bounded fixture candidates and incident provenance across workspaces, implement validation/evaluation/approval/atomic ingestion/rollback for a fixture corpus change, broaden security/failure/resource checks, and consolidate reproducibility, dataset/decision cards, threat model and demo walkthrough. Preserve zero-cost offline execution and serial memory guards. Request separate approval for any push/deployment, and owner choice before applying a license. Do not advance automatically.
