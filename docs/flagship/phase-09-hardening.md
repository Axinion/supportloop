# Phase 09 follow-up — dependency remediation

December 14, 2026, America/Chicago. The owner approved continuing after Phase 09's local review checkpoint. The roadmap ends at Phase 09; this is its security follow-up, not an invented Phase 10. All existing uncommitted Phase 09 work/evidence is preserved. No push/deploy/billing/license choice is authorized by this continuation.

## Plan and acceptance gates

Test a small compatible candidate in an ignored overlay before changing the working environment: FastAPI 0.140.0, Starlette 1.3.1, python-dotenv 1.2.4, plus required annotated-doc 0.0.4. Official package metadata supports Python 3.11 and the selected Starlette; OSV candidate lookups report no known findings for these framework versions. Prefer this line over newer FastAPI versions requiring an additional telemetry dependency. No extras, HTTPX2, CLI or telemetry package is needed.

Inspect the generated schema and fix any application compatibility issue narrowly; preserve sanitized validation errors and existing transport/access/action semantics. Then verify full isolated API/SQL/voice regressions, protected contracts, targeted advisory regressions, serial build/types/browser smoke, installed environment consistency and fresh Python/npm audit. Patch only approved dependency/Docker/schema-compatibility differences in immutable-contract guards; do not waive arbitrary drift. Update evidence/current docs while retaining earlier reports as historical observations. Continue using one memory-guarded job at a time and stop owned services.

Candidate overlay inspection found two new optional upstream ValidationError schema fields (`input`, `ctx`). SupportLoop already returns a fixed sanitized error string, never either field. A narrow application OpenAPI compatibility wrapper can preserve the existing published shape without permitting payload/error leakage. Further results will be recorded after execution; this is not a pass claim.

## Result — known dependency findings resolved locally

| Package | Before | Tested pin | Scope |
| --- | --- | --- | --- |
| FastAPI | 0.115.14 | 0.140.0 | Supports the patched Starlette line without adding the later telemetry dependency. |
| Starlette | 0.46.2 | 1.3.1 | Candidate OSV check clean; focused Host/Range regressions plus full application tests. |
| python-dotenv | 1.2.1 | 1.2.4 | Clears the reported set_key advisory; existing app only reads environment configuration. |
| annotated-doc | Absent | 0.0.4 | Required by FastAPI; ~5 kB wheel, no CLI/telemetry/browser bundle. MIT notice added. |
| pip | 24.3.1 | 26.3.1 | Project virtualenv/build tooling, pinned separately. |
| setuptools | 75.6.0 | 84.2.1 | Project virtualenv/build tooling, pinned separately. |

Selection used [official FastAPI metadata](https://pypi.org/pypi/fastapi/0.140.0/json), current OSV candidate queries and installed dependency metadata. The unchanged Pydantic, HTTPX, voice and database dependencies remain compatible (`pip check` passes). No HTTPX2, hosted service, model or new paid resource was added. Starlette emits a TestClient deprecation warning for the existing still-supported HTTPX adapter; it is retained in logs rather than suppressed or used to justify an extra dependency.

The candidate overlay passed the original **160 tests** before installation. Five focused framework tests passed there too. The actual updated virtualenv then passed **165/165 Python tests in 27.200 seconds**, including the prior SSE/cancel/retry, WebSocket/voice epoch/teardown, exact confirmation, receipt races, cross-owner/role/retention and safe replay regressions. The five added tests cover Host-header path/authority poisoning, bounded reversed/overlapping Range merging and normal/invalid HTTP ranges, sanitized invalid-body responses and host rejection, exact repeated OpenAPI generation, and limiting the schema wrapper to optional validation fields. These are finite regression tests, not load/penetration testing.

A new **ten-assertion real local browser check / two screenshots** uses one page/context against updated FastAPI/Starlette and disposable PostgreSQL: customer handoff, role grant/assignment/takeover, reviewed human reply, private-note isolation, voice disabled under human control, Range206/CSP behavior, mobile overflow and no browser exceptions/external requests. One context/page replaces multi-page testing to keep RAM bounded. The previous Phase09 public fixture walkthrough remains its **85 assertions / 17 screenshots** historical checkpoint; it was not relabeled as newly rerun coverage.

Fresh final OSV audit completed on **32 actual installed Python versions with zero known findings**. Fresh npm audit also reports zero known findings. Packaging consistency passes. Audit exit codes now fail closed: 0 clean, 1 findings, 2 incomplete; **three offline audit-gate tests** verify these outcomes and redaction of network-error details. No advisory is waived or mislabeled as fixed without installing/testing the selected versions.

## Contract preservation and build changes

New FastAPI adds optional `input`/`ctx` fields to its standard validation schema. The existing SupportLoop handler returns a fixed safe string and does not expose either. A narrow `schema_compat.py` wrapper preserves the published schema exactly, including the cached-generation path; the handler itself is unchanged. Generated OpenAPI/TypeScript files are unchanged. All existing paths/models and optional reviewed additions still pass the original additive contract comparison.

The exact main.py import/hook and compatibility module hash are checked against the Phase00–03/60047de sources; the other **26 runtime/schema assets** remain byte-identical. Contract checks also pin exact requirements/Docker changes, leaving the other **20 protected baseline assets** unchanged. Migrations, canonical knowledge, source permissions, action authority and runtime decision policies are unchanged. Historical artifacts/hashes remain historical, rather than being regenerated to conceal changes.

`requirements-tooling.txt` pins pip/setuptools separately from application requirements. Docker and manual CI install those binary tooling wheels before application dependencies; the earlier review-artifact COPY remains. New-install instructions and third-party notices are updated. The full Linux image was not built (Docker is unavailable here), so no container/OS/interpreter clean-audit or Linux speech claim is made. Manual-only CI was updated but not pushed or dispatched; free Actions allowance is still unverified.

TypeScript and direct Vite build pass, with the existing >500 kB lazy-Lab warning visible. npm format check, Ruff, protected UI/evaluation contracts, release provenance, 16 offline baseline guards and git whitespace checks pass. The new audit tests use no network; real advisory lookups send only public package names/versions. No new training/benchmark run or tuned holdout is involved.

## Resources, cleanup and handoff

Serial nice-15 jobs, one worker, explicit moderate guard: 1 GiB sampled project RSS / Node old heap256 MiB / reported headroom floor20%, critical/unknown stop. Full updated-environment suite sampled **250 MiB**; real API/DB/browser combined **524 MiB** (536288 KiB), minimum reported headroom26%, no guard stop. Type/build samples were ~391/~369 MiB. Pressure warning was present, never critical. Sampling omits compressed/graphics/user-app memory and can miss transients; single-child high-water marks are separately preserved. These measurements are not hard OS limits or production-capacity/FPS guarantees.

Task-owned DB/API/browser services are stopped. Pre-existing port48240 service was left untouched and can still have older modules loaded; deployed and other running environments were not upgraded by changing this checkout. Candidate overlay is removed after validation to reclaim its ~2.7 MiB; metadata, actual logs and source hashes remain in [evidence](evidence/phase-09-hardening/verification.json).

Current README, status, architecture, threat/decision cards, integration/reproduction/demo guides and handoff reflect the resolved local dependency blocker. Earlier Phase09 report/evidence still describes its original blocked checkpoint. Human research/policy review, real semantic calibration, physical voice/hosted capacity, full container/OS validation and owner license choice remain pending; no Phase05 candidate was enabled. No project license, new commit/push, deployment, billing change, production mutation or live provider/model call occurred.

Stop for owner review. The roadmap has no automatic Phase10; any further release validation, license application, push or deployment must follow the owner's explicit scope/approval.
