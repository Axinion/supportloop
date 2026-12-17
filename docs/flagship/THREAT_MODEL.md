# Threat model and release gates

Phase 09, December 14, 2026. Fictional accounts do not remove the need for isolation. This is a finite tested threat model, not a certification.

| Boundary / threat | Enforced control and evidence | Remaining risk |
| --- | --- | --- |
| Visitor → other session / role escalation | Owner-cookie hash, server role grant, expiry/generation/version checks. Ticket, session, trace and new Phase 09 API tests exercise cross-owner denial and forged browser metadata. | Browser theft/XSS can compromise that browser's owner cookie; production penetration testing unavailable. |
| Browser → mutation / CSRF | Existing origin/client header checks; new handoff/agent-access foreign-origin checks. Agent URL or fixture storage grants no API authority. | Proxy/host deployment behavior not revalidated; framework advisories below. |
| Prompt / retrieved document → action | Exact canonical citation validation, intent coverage, server identity/tier gates, exact unexpired confirmation, atomic operation receipts. Injection query/document/candidate and duplicate/stale/replay tests. | Arbitrary trusted corpus editing is outside the bounded fixture publisher; human policy review remains necessary. |
| Review → corpus change | CLI allows only the exact versioned public clarification document, baseline hash and evidence/evaluation binding. Actual existing SQL publish/verify/restore in forced-rollback local transaction, plus injected-failure test. | Smoke checks do not establish independent answer quality or authorize production publication. |
| Fixture store → customer reply | Namespaced tab-scoped IDs only, bounded schema parsing and fixed public text. Notice feature/time checks and dismissal/merge revocation; release reset/rollback. VM tests and browser journey. | User can edit their own valid fixture state. It is a simulation, never a security authority. No multi-tab synchronization guarantee. |
| Text/export → browser execution | React renders text, no HTML insertion from candidates or messages. Browser malicious-HTML test; JSON export, bounded allowlists. | No comprehensive third-party accessibility or XSS audit; see the updated advisory gate below. |
| Replay → provider / duplicate write | Scoped read-only DB recordings, no engine dispatch; execution sentinels, receipt snapshots and recording tests. | Original execution is stateful; only the recording path is read-only. |
| Failure/resource pressure → availability | Existing reservation ceilings, stale-lease recovery, bounded events and retention, serial one-worker local harness, voice teardown tests. | No uncontrolled hosted load test; sampled process RSS is not production capacity. |

## Initial dependency findings — remediated in the follow-up

Read-only npm audit reported zero known findings in the existing lockfile. OSV audit of the 31 installed Python package versions found four affected packages: Starlette 0.46.2, python-dotenv 1.2.1, pip 24.3.1 and setuptools 75.6.0. Alias IDs overlap; do not count each alias as a separate vulnerability. Exact responses are preserved with evidence.

Starlette's [multipart parsing advisory](https://osv.dev/vulnerability/GHSA-2c2j-9gv5-cj73) fixes at 0.47.2; its [Range-header denial of service](https://osv.dev/vulnerability/GHSA-7f5h-v6xp-fcq8) fixes at 0.49.1. Static FileResponse is used, so dismissing all findings as unused would be wrong. Additional current host/path, form-limit and endpoint dispatch advisories require the 1.x series; Windows UNC behavior is not the Mac/Linux target but remains an upstream finding. The pinned FastAPI 0.115.14 requires Starlette >=0.40,<0.47 according to [package metadata](https://pypi.org/pypi/fastapi/0.115.14/json). Overriding that constraint would be an incompatible upgrade, not a safe patch.

The python-dotenv [set_key symlink advisory](https://osv.dev/vulnerability/GHSA-mf9w-mj56-hr94) fixes at 1.2.2; this app calls load_dotenv, not set_key. pip/setuptools findings affect package acquisition/build tooling, not an application route. Their installed versions remain an environment risk; no malicious package was tested or installed. No dependency was silently upgraded and no advisory is waived. A separate compatible framework/toolchain upgrade with API/OpenAPI/streaming/voice regression and fresh audits is required before external release. The original protected dependency pins stay intact; this phase does not claim production readiness.

No production secrets or operational content are imported into the public fixture artifacts. No license was assigned to project code; owner selection remains pending. Push/deployment require explicit approval.

## Current dependency checkpoint — December 14, 2026

The [Phase 09 hardening follow-up](phase-09-hardening.md) resolves the four previously flagged installed Python packages. Tested pins are FastAPI 0.140.0, Starlette 1.3.1, python-dotenv 1.2.4 and required annotated-doc 0.0.4; separate tooling pins upgrade local pip to 26.3.1 and setuptools to 84.2.1. Docker/CI setup now installs those pinned packaging tools first. These versions were selected using official package compatibility metadata and current OSV candidate queries, then tested in an isolated overlay before the working environment was changed.

Fresh OSV audit completed for 32 installed versions with **zero known findings**; fresh npm audit also reports zero known findings. Audit exit codes now distinguish clean (0), findings (1), and incomplete (2), with three offline negative/positive gate tests. No finding is silently waived. These are current Python/npm advisory results, not an OS/container/interpreter audit or proof of security.

The existing published OpenAPI and safe validation-error response remain identical. A narrow schema wrapper omits the two newly documented optional upstream input/context fields that the app does not return. Exact contract checks pin dependency/Docker changes and this runtime hook/module. The full updated-environment suite passes 165 tests, including five focused Host/Range/schema/error tests; ten real local browser checks verify handoff, takeover, note privacy, CSP and static Range behavior.

Remaining release gates are independent human research/policy review, owner license choice before applying one, full Linux image/OS audit, physical voice/hosted capacity validation and explicit deployment approval. The older framework advisory blocker above is historical and no longer applies to the tested local environment. Existing already-running or deployed services have not been restarted or upgraded by this work.


## Container-input validation checkpoint — December 16, 2026

The prior Docker COPY addition alone was insufficient: `.dockerignore` still removed its review JSON. The narrow ordered exception is now tested alongside root/nested environment, local configuration, Git, dependency, build and evidence exclusions. A standard-library actual-disk preflight rejects unsupported syntax and symlinks; it does not implement all Docker semantics or replace an actual image build. Current application/dependency/citation/action invariants are unchanged and all 165 regressions pass again.

The previous invalid workflow YAML is repaired locally, parsed and guarded against the pip colon-space regression. A manual public-standard-runner Linux job is prepared with no push/deploy/cache/artifact upload and a bounded offline container smoke. No new job has run. Container/OS/interpreter, physical-acoustics and hosted-capacity gates remain open. Public repository/standard-runner free policy is verified for this date; recheck if visibility/runner policy changes.

Human reviewer fields and all 18 decisions in the new [review pack](review/PACK.md) are blank. The pack shows existing author labels and public excerpts; it is not blind independent evaluation, a new benchmark result, or publication/deployment approval. Reviewed ledger entries would be self-attested metadata, not server authority.
