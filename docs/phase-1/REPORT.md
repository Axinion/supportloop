# Phase 1 foundation • November 29, 2026

**Local implementation and live database acceptance passed. Public deployment remains pending access.** The product shell runs against the real Supabase project. No model requests or paid services were used during Phase 1.

## Delivered

| Area | Implemented behavior |
| --- | --- |
| Session access | Opaque HttpOnly owner cookie, hash stored server-side, owner check on every session route, 24-hour expiry, Secure cookies in production and same-origin browser requests. |
| Persistence | Postgres sessions, messages, customer snapshots, request ledger, run/event foundation. Messages and mode survive reload and process restart. |
| Concurrency and retries | Row locks, expected versions, stable message IDs, creation keys, mutation request fingerprints and transactionally committed outcomes. Repeated resets preserve later messages. |
| Fixtures | Six fictional accounts, copied per session. Scenario switching restores that visitor's fixture and clears that session's messages after confirmation. |
| Interface | Responsive React/Vite workspace with DM Sans, Tailwind and a shadcn-style Button primitive using Radix Slot/CVA. Chat composer, saved-message state, public policy viewer, scenario selector, mode controls, session details, and collapsible diagnostics. |
| Contracts | Pydantic validation, exported OpenAPI and generated TypeScript definitions. Initial discriminated run-event union has schema version, session/run/turn IDs, sequence, timestamp, root event type and typed payload. Extend it for later tool/voice events. |
| Deployment preparation | Single-origin FastAPI + built React, Node 24/Python 3.11 multi-stage Dockerfile, Render Free Blueprint, private server environment configuration, setup/migration commands and pinned dependencies. |

Application code is in `apps/api/supportloop` and `apps/web/src`. Shared contracts are in `packages/shared`, fixtures in `fixtures/customers.json`, and SQL in `db/migrations`. Both migrations were generated using the Supabase CLI and applied through the connected Supabase tool. The migration command verifies SQL against the remote ledger and reports both as already applied.

## Verification

| Check | Result / limits |
| --- | --- |
| Production frontend build | Passed with Node 24.11.1, TypeScript 5.9.3 and Vite 7.3.8. Browser assets contain no configured credential values. |
| Lint and formatting | Ruff check, Ruff format and Prettier check passed. Dependency check passed. npm reported zero vulnerabilities when the lockfile was refreshed. |
| Live HTTP + Supabase acceptance | Eight tests passed. Own test records were deleted afterward. Checks include create retry, create retry after scenario switch, expiry, committed message reload, simultaneous identical writes, changed-input/stale-version conflicts, missing/wrong owner credentials, reset replay, other-visitor isolation, fixture replacement, mode memory, CSRF guard, input validation, restricted source rejection and unavailable model metrics. |
| Browser walkthrough | Desktop 1440×1000 and mobile 390×844. Real message saved, restored after reload and API process restart, switched chat → voice shell → chat with message retained, opened exact public policy passage/version, opened diagnostics, switched to Starter via confirmed reset. Mobile document width matched viewport width. |
| Security advisor | Six informational notices for RLS-enabled tables without policies. These are deliberate backend-owned tables in a private schema, with browser-role schema/table privileges revoked. Browser access goes through owner-checked API routes. No warning/error findings returned by the security check. [Advisor explanation](https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy) |
| Hosting | Pending. Render plugin discovery showed the integration available but uninstalled. No source repository or Git remote is configured in this workspace. Docker is unavailable locally, so the container image build remains untested. |
| Voice/model integration | Future phases. Microphone is disabled in this shell. No generated answers, tool progress, transcript waveform, prompt traces, token totals or model costs are fabricated. |

## Consequential decisions

The frontend and backend share one origin and one Render service. This simplifies HttpOnly cookies and avoids third-party cookie dependencies. Vite proxies API requests during development. Cookies are never exposed to JavaScript. Public fictional scenario summaries can be inspected before demo identity verification, while account facts remain in backend snapshots.

The foundation uses the configured privileged database connection with explicit API ownership checks. It enables RLS and revokes browser roles on the private application schema. A dedicated least-privilege service role can be introduced when the later orchestration privileges are known.

Sessions expire after 24 hours. Automated deletion is still pending for the retention phase, and the UI describes seven days as the planned maximum retention. The initial bounds are 20 messages and 200 mutation requests per session and 12 active sessions per owner cookie. Broader public-demo quotas and scheduled cleanup remain Phase 6 work.

## Remaining Phase 1 acceptance

1. Connect an authorized Render Free/Hobby workspace and make the source available through a repository Render can access. Verify the workspace has no payment method before deployment.
2. Build/deploy the prepared image, configure the server-side DATABASE_URL and let RENDER_EXTERNAL_URL supply the canonical HTTPS origin.
3. Repeat create, save, reload, mode and reset checks in two isolated browser profiles against that public URL. Verify Secure/HttpOnly cookie flags and cold-start behavior.

The live voice and hosted speech-performance gates from Phase 0 also remain open for their integration phases. Phase 2 can start locally on request with the remaining deployment gate explicitly tracked. See [the continuation prompt](PHASE_2_PROMPT.md).
