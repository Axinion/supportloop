# Phase 09 — Closed loop, security and release review

Started December 14, 2026, America/Chicago. Branch `codex/phase-09-release`, baseline `60047de` (Phase 00–08 committed/pushed by owner request). Phase 09 is local; no new push/deploy is authorized.

## Plan and gates

1. Connect synthetic gap provenance and approved incident notices across the Lab and offline customer/agent-context views, with bounded tab-scoped persistence, revocation, reset and defensive parsing. No browser state grants backend authority.
2. Add a bounded fixture candidate, version/hash/provenance validation, candidate-specific smoke evaluation and simulated approval; exercise the existing atomic `publish` function on the disposable loopback DB, verify, then restore the exact prior corpus. Failure paths must rollback; no provider embeddings or production writes.
3. Extend security/failure regression for tampering, stale approval, scope, indirect injection/XSS, cross-session/origin/replay controls. Existing tests remain relevant finite evidence.
4. Add secret-free offline CI; audit dependencies without blind upgrades. Measure resource/payload/DB observations. Consolidate setup, threat/decision/dataset cards, reproducibility and walkthrough. Do not apply a license without owner choice.

No new application dependencies or migrations planned. Preserve all frozen runtime/schema contracts, earlier evidence and research gates. Use serial nice-15 memory-guarded checks, one browser context/page, then cleanup. Acceptance: full Python suite with isolated prerequisites, protected contracts, build/types/format, offline browser workflow/revocation/reset/security, deterministic artifact reproduction and publication/rollback evidence. Independent human review, semantic calibration and hosted/live-provider validation remain outside these synthetic checks. Final results will be appended after execution; do not treat this plan as a pass.

## Implemented checkpoint

The existing Lab now connects a reviewed synthetic gap to one **fixed public clarification candidate**, independent of arbitrary draft prose. The real owned controlled API journey creates a missing-evidence ticket and scoped trace, and exports a new proposed regression case. The proposed case remains outside the frozen benchmark and awaits human review. Its backup-topic link to the historical mixed backup/audit cluster is explicit fixture mapping; no claim is made that the earlier analytics were rerun on new operational data.

The CLI validates schema/version/effective date, original corpus SHA-256, cluster membership and baseline evaluation ID. The exact candidate text is allowlisted. Candidate-specific gate/approval IDs bind hashes; stale/unknown/private/injection edits are rejected. It calls the existing advisory-lock atomic `publish` on the provider-disabled disposable database, verifies the public canonical citation and tamper rejection, restores prior versions/vectors through the same function, compares full snapshots, then forces transaction rollback. An injected post-publication error is also rolled back. This is a real SQL ingestion rehearsal, **not a committed release or production publication**. Both successful independent rehearsals reproduce after excluding the observed database-size field; the public receipt excludes it. Synthetic basis vectors are never marketed as semantic embeddings.

Tab-scoped fixture storage carries only fixed public candidate/notice IDs and stages. Defensive size/schema parsing fails closed; no arbitrary text or private content is stored. Reviewed/approved notices inform subsequent offline customer replies and simulated agent context only when feature/time match. Dismissal/merge revoke notices; draft edits revoke the linked candidate; rollback/reset remove its future use. User-editable browser state grants no server authority. The live agent/customer runtime does not read this store. Real human review, durable operational publication and live incident integration are not claimed.

The offline context was moved out of the desktop-only sidebar into a collapsible panel available at 375 px. Desktop/mobile release and customer-context captures were inspected. Existing Lab theme/viewport/keyboard-dialog checks are retained; this is not a formal WCAG certification. The Lab remains a lazy-loaded artifact view; its sizeable research payload is disclosed below.

One exact Dockerfile COPY addition includes the review artifact imported by the Lab; without it the existing Docker build context lacked that file. The contract guard pins that precise addition against baseline, preserving the other 21 immutable baseline assets and all original API paths/models, optional reviewed additions, 20 canonical public fixture guides, 27 Phase 03 runtime/schema files and ten migrations. No dependency pin, production module, migration or API route changed. Full Linux Docker image/speech execution was not run on this RAM-constrained Mac; static frontend build and COPY contract pass, not container acceptance.

## Actual validation

| Gate | Result |
| --- | --- |
| Full local Python | **160/160**, 27.229 seconds; eight added gate/SQL/security/journey tests beyond Phase 08. One API worker, isolated TLS Postgres, controlled providers/embeddings. |
| Browser | **85 assertions / 17 screenshots**, actual final build, one browser/context/page; zero API/external requests. Release handoff/approval/activation/citation, edit invalidation, rollback, notice relevance/expiry/revocation, reset, tampered storage, HTML escaping and mobile context. |
| Defensive fixture store | **25 assertions**, VM-only; malformed/oversize/unknown/stale/denied storage, relevant/irrelevant/expired notice, release invalidation. |
| Existing offline/client guards | 16 offline Python guards (subset of full suite), five memory-guard tests, history/audio/voice/API recovery checks pass. |
| Type/build/format/lint | TypeScript, Vite, npm format check, Ruff including flagship/historical directories, protected contracts, release artifact provenance and git whitespace check pass. |
| Reproduction | Two local SQL rehearsal receipts/public fixture match after excluding observational DB size. Journey UUIDs are intentionally fresh; protocol/case/decision remain fixed. |
| Advisory audits | npm: zero known lockfile findings. OSV: completed on 31 installed Python package versions, four affected packages. **Not a clean release gate.** |
| CI | Secret-free manual-only Linux workflow authored with official tag-resolved immutable Action hashes; no remote run/free allowance verification. No automatic quota consumption, deployment or hosted load test. |

Initial failures are retained in evidence: the first browser attempt could not reach a hidden mobile sidebar control (fixed by exposing context in all sizes); a new test initially expected uppercase trace decision although the existing contract is lowercase (assertion corrected, no runtime change); initial voice/client guard invocation omitted the required experimental VM flag (corrected invocations pass). Earlier reports are not relabeled as passes.

## Resources and evidence

Checks were serial, nice 15, one worker with Node old heap 256 MiB and explicit moderate guard (1 GiB sampled tree ceiling / reported headroom floor 20%, critical/unknown pressure stops). Final suite sampled **245 MiB**, types **377 MiB**, build **352 MiB**, final browser **814 MiB** (833360 KiB), minimum reported headroom 29% for the final browser. Warning pressure was present, never critical; no resource guard stop. Build `/usr/bin/time -l` observed 1.67 s wall / 1.90 s user / 0.31 s system, single-command maximum RSS 480362496 bytes (~458 MiB), zero swaps. Different scope/sampling explains the build RSS difference; these are not OS hard caps, total desktop RAM, sustained capacity or FPS guarantees.

Final JS assets: customer/main 375894 bytes (115746 gzip), lazy Lab 907547 bytes (66979 gzip); CSS 68521 bytes (12886 gzip). These are file-size measurements, not network latency. Vite's >500 kB Lab warning remains visible; no extra chart/ML dependency was added. Prior-to-rehearsal database size was 31659699 bytes (~30 MiB); it is a point observation, not a retention-growth benchmark. Transaction rollback restores logical rows, not a claim of zero database allocation/dead tuples. Existing cleanup/expiry tests remain finite evidence of retention.

[Evidence manifest](evidence/phase-09/verification.json) preserves source/artifact hashes, command logs, public receipt/journey, failed attempts, advisory responses, payloads, sampled memory and selected final screenshots. Task-owned DB/API/browser/static services are stopped. The pre-existing port48240 service is left alone. No model call, new spend, deployment, new push/commit, production mutation or project license assignment occurred.

## Release blockers and next review

**Local implementation ready for owner review; external release is blocked, not “production-ready.”** [Threat model](THREAT_MODEL.md) records the exact advisory scope. FastAPI 0.115.14 requires Starlette >=0.40,<0.47; Starlette fixes begin above that range and further findings require 1.x. Overriding the pin alone would be incompatible. A compatible framework/toolchain upgrade must preserve API/OpenAPI, SSE, cancellation/retry/voice and full security tests, then rerun audits. python-dotenv's vulnerable set_key is unused here, while pip/setuptools findings concern the installed packaging environment; neither is silently waived. No blind upgrade or false clean audit was performed.

Human policy/label review, independent semantic/calibration evidence, hosted cold start/load/resource limits, physical acoustics and full Linux container validation remain pending. No candidate from Phase 05 is enabled. The new CI has not run on GitHub. [Dataset card](DATASET_CARD.md), [decision card](DECISION_CARD.md), [reproduction guide](REPRODUCIBILITY.md), [walkthrough](DEMO.md), README and architecture/handoff/status are updated. Third-party notices remain; owner license choice is still required before applying a project license.

Stop at this Phase 09 review boundary. No automatic push, deployment, billing or release approval follows from simulated fixture review.
