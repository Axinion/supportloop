# Phase 01 — Premium UI and application shell

Owner approved continuation on December 9, 2026. Implementation is ready for review on `codex/phase-01-ui`, based on `248720e0ef6bdff2c813588dc29f9893fcb21b06`, carrying the uncommitted Phase 00 audit forward. **Available Phase 01 gates pass; full database/API and physical voice acceptance remain blocked. Phase 02 has not started.** No completion commit, push or deployment is claimed.

## Approved change list and prerequisites

- Extract shared shell, dialogs, conversation, voice presentation and diagnostics from the existing UI. Preserve the live hooks and backend contracts.
- Consolidate styling into semantic tokens, light/dark/system themes, responsive navigation, command palette and accessible customer layouts.
- Add searchable browser-local live history, with server authorization on every reopen, bounded by existing expiry.
- Add an explicit offline fixture workspace using public synthetic seeds and read-only outcomes. No provider, database or microphone access in fixture mode.
- Verify responsive rendering, theme/keyboard/focus behavior, long citations and fixture controls; exercise the live hooks with intercepted deterministic transport, plus the existing regression scripts.

Dependencies: existing React, Tailwind v4, Lucide, Radix Slot/CVA, DM Sans and Playwright core suffice. No new application dependency or migration is planned. No backend/schema/provider/retention/quota change is authorized by this phase. The Phase 00 isolated database/API and physical voice prerequisites remain unavailable; fixture/browser results must remain distinct from full backend acceptance.

## Acceptance checks

Build, lint, formatting, offline Python guards, unchanged OpenAPI/backend/corpus/migrations, existing Node DSP/resource/API checks; browser smoke at 375/768/1024/1440, light/dark/system, reduced motion, keyboard commands, dialog focus/restoration, reader scroll, completion announcements, citations, exact live confirmation payloads, Stop/Retry/reconnect, errors and fixture isolation. Capture before/after evidence. Report remaining integration blockers and stop before Phase 02.

## Implemented behavior

The existing live state owner moved from `main.tsx` into `live-workspace.tsx`; `main.tsx` now selects the explicit runtime mode. `use-chat.ts`, `use-voice.ts`, `api.ts`, `account-controls.tsx`, the audio worklet/protocol and generated API contracts remain byte-identical. Presentation extraction retains the live reset, versioned mode changes, uncertain mutation retry, exact confirmation, source requests and scoped inspector. Theme, sidebar and modal changes do not remount the live hooks.

The new shell includes a collapsible desktop sidebar, mobile navigation dialog, breadcrumbs, customer workspace context, actual command search with keyboard navigation, settings and light/dark/system preferences. The command palette includes only working customer, knowledge, inspector, new-conversation, details and appearance actions. Agent/engineering destinations are absent until their features are usable. Settings explains their later-phase status; choosing a visual mode never grants server authority.

Styling is consolidated into one semantic token system for backgrounds, surfaces, text, accent, status, focus, spacing, radius and elevation. Both modes reuse the existing Button primitive and new shared modal, message list, source drawer and shell. Existing DM Sans assets/licenses and Lucide remain; no assets or dependencies were purchased or added. Dialogs use the native modal/inert boundary, explicit focus wrapping and opener restoration; reduced-motion rules cover animations and transitions. Completion announcements are separate from streamed tokens.

The customer conversation now has compact message grouping, versioned source chips/drawers, a scrollable transcript, contextual account controls, a focused composer, visible failure/recovery controls and unavailable voice states. Readers can scroll back without new tokens pulling them to the bottom, and Jump to latest resumes following. A readonly composer preserves focus during generation; send guards and hook locking remain intact. Voice meters and waveforms still derive from the unchanged hook's real input/output signals.

Live history indexes up to 24 sessions actually created/loaded here. It stores scenario title/customer/expiry metadata, never conversation text, challenge values, proposals or credentials. Opening an entry always performs the existing scoped server GET; rejected/expired entries are removed. Metadata expiry is pruned on reads and once per minute while the live UI is open; browser storage cannot physically erase data while the app is closed. Existing server retention is unchanged. Drafts across history selections stay in memory only. This is explicitly browser-local history, not an invented server-wide session index.

The separate `/?mode=fixture` workspace works without FastAPI, PostgreSQL, Gemini or speech assets. It has six authored synthetic customer journeys, 20 bundled public canonical excerpts, source browsing/search, local practice questions, Stop/Retry, reset and readonly workflow outcomes. Replies use deterministic bounded topic selection, with unsupported-topic/injection fallbacks; there is no ML/retrieval quality claim. There are no fake verification, confirmation, agent or incident controls. Example amounts are labeled authored/read-only, never current proposals or receipts. Fixture messages remain in memory and reset on reload. Theme/sidebar preferences are the only fixture persistence.

Root `/` and `/?mode=live` preserve the existing live route. Settings requires deliberate confirmation to switch runtime modes, and never passes fixture messages/identities into live calls. Fixture mode mounts neither live hook and makes zero API requests. The backend, private schema, exact action authorization, expiry clocks, reservation ceilings, retention, provider configuration and deployment settings are unchanged.

## Test results

Fresh outputs, sanitized synthetic requests and screenshots are in [evidence/phase-01](evidence/phase-01/). [verification.json](evidence/phase-01/verification.json) pins source hashes, build artifacts and provenance.

| Check                                      | Observed result and scope                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| ------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Production build                           | PASS, Node 24.11.1, TypeScript + Vite. Final main JS 324.22 kB / 101.30 kB gzip; CSS 40.97 kB / 8.69 kB gzip. These include offline seeds; no runtime capacity inference.                                                                                                                                                                                                                                                                                               |
| Existing lint/format                       | `npm run lint` and `npm run format:check`: PASS. Lint includes frontend type/build and backend Ruff, not ESLint. New flagship Python/JS scripts separately pass Ruff/Prettier checks.                                                                                                                                                                                                                                                                                   |
| Existing offline Python guards             | `check-baseline.py`: 16/16 PASS; dotenv/credentials/connections disabled. Current run about 0.007 s, recorded exactly in regression output.                                                                                                                                                                                                                                                                                                                             |
| Contract and public-source integrity       | `check-ui-contracts.py`: PASS. All 24 Phase 00 protected files unchanged, exact OpenAPI equality, all 20 current public fixture sources match canonical values/checksums/date/access. No private source added to the browser seed.                                                                                                                                                                                                                                      |
| Metadata history                           | `test-history.mjs`: PASS. 24-entry cap, deduplication/removal, expired/invalid pruning, no transcript/code persistence, malformed/unavailable storage fallback.                                                                                                                                                                                                                                                                                                         |
| Existing Node scripts                      | DSP/protocol, voice resource recovery, API recovery: all PASS. Preserve three-rate resampling, silent monitoring, stale/gapped audio rejection, permission/cleanup/AudioContext handling and safe HTTP recovery.                                                                                                                                                                                                                                                        |
| Fixture browser                            | `phase-01-smoke.mjs`: **47 assertions PASS**, eight responsive/theme captures plus source drawer. Zero API/external requests and zero runtime errors. Tests actual built UI, fixture controls, history filtering, source/version/date, exact example amount/read-only boundary, Stop/Retry, XSS text rendering, completion announcements, theme changes, navigation and keyboard/focus behavior.                                                                        |
| Live client browser                        | `phase-01-live-client.mjs`: **15 assertions PASS**, actual live hooks against disposable localhost HTTP/SSE. Includes positive reconnect cursor and duplicate replay, one question, focus/reader scroll, Jump, exact-run Stop, Retry, dedicated verification, exact unformatted proposal submission/receipt display, context-preserving mode change, scoped history GET/rejection and long mobile citation wrapping. It does not prove backend authorization/atomicity. |
| Comparable live-presentation capture       | Phase 00 harness rerun against the final UI: 13 captures, four widths, citation dialog, exact confirmation visibility, diagnostics/voice/storage failure states and keyboard restoration. Zero measured horizontal overflow, unexpected request or runtime error. API responses remain synthetic.                                                                                                                                                                       |
| Contrast                                   | Thirteen semantic foreground/background pairs per theme checked with WCAG luminance calculation; minimum **4.81:1 light**, **6.19:1 dark**. This is scoped token contrast, not a full rendered-state audit or WCAG certification.                                                                                                                                                                                                                                       |
| Full Python integration                    | **BLOCKED, not rerun with missing prerequisites.** Phase 00's 73-test attempt had 16 passes/57 unique errors (65 entries with cleanup failures). One isolated synthesis rerun then passed; 56 DB/API cases still need an isolated target/local API. No historical pass is promoted to current acceptance.                                                                                                                                                               |
| Real provider/physical voice/host capacity | Not executed. No live quota or microphone access used; Vosk assets absent. Fake-device/client tests are not ASR/acoustic/capacity evidence.                                                                                                                                                                                                                                                                                                                             |

Initial harness attempts exposed ambiguous citation selectors, an asynchronous system-theme event assumption, a role=heading selector for a role=status element, and a contrast calculation that did not expand CSS shorthand. The harness was corrected; final checks above passed. The initial client failure report is retained as historical harness evidence. Visual review also prompted stronger light muted-text contrast. Failures were not recast as successful product runs.

## Reproduce locally

Use Node 24.11.1 and Python 3.11.11. In this checkout the ignored Node toolchain is under `.local/toolchain/node_modules/.bin`; prefix commands with `env PATH="$PWD/.local/toolchain/node_modules/.bin:$PATH"` when necessary.

```sh
npm run build
npm run lint
npm run format:check
.venv/bin/python scripts/flagship/check-baseline.py
.venv/bin/python scripts/flagship/check-ui-contracts.py
node --experimental-vm-modules scripts/flagship/test-history.mjs
node scripts/phase-5/test-audio.mjs
node --experimental-vm-modules scripts/phase-6/test-voice-recovery.mjs
node --experimental-vm-modules scripts/phase-7/test-api-recovery.mjs
node scripts/flagship/phase-01-smoke.mjs
node scripts/flagship/phase-01-live-client.mjs
node scripts/flagship/capture-baseline.mjs .local/phase01/new-capture
```

Browser scripts require installed Chrome at the default macOS path, or `BASELINE_CHROME`. They save to ignored `.local` by default. The live-client harness starts/closes its own disposable localhost server, blocks external requests, and uses synthetic data only. No server is left running after browser verification. Do not point the original mutating integration suite at a shared production/demo database.

For a human preview, run `npm run dev` and open `http://127.0.0.1:5173/?mode=fixture`; no API is needed. Open root/live only with a configured local backend. The hosted URL still serves the previously deployed version; this upgrade has not been pushed or deployed.

## Before and after screenshots

All examples use fictional data. Fixture screenshots identify the mode in-product; synthetic live captures carry a watermark. Compare layouts using the matching synthetic live captures; the offline screenshots show the additional fixture mode. Desktop is 1440×1000, mobile 375×844; tablet/intermediate checks cover 768 and 1024 px. Full-page baseline outputs may have different vertical dimensions from the fixed application viewport.

| View                                     | Before                                                     | After                                                                                                                                                                                                     |
| ---------------------------------------- | ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Desktop cited conversation, same harness | [Phase 00](evidence/phase-00/screenshots/cited-1440.png)   | [Phase 01](evidence/phase-01/live-baselines/cited-1440.png)                                                                                                                                               |
| Mobile exact proposal, same harness      | [Phase 00](evidence/phase-00/screenshots/proposal-375.png) | [Phase 01](evidence/phase-01/live-baselines/proposal-375.png)                                                                                                                                             |
| Mobile evidence, same harness            | [Phase 00](evidence/phase-00/screenshots/source-375.png)   | [Phase 01](evidence/phase-01/live-baselines/source-375.png)                                                                                                                                               |
| New offline workspace                    | Not previously implemented                                 | [Light desktop](evidence/phase-01/fixture-browser/light-1440.png), [dark mobile](evidence/phase-01/fixture-browser/dark-375.png), [dark source drawer](evidence/phase-01/fixture-browser/source-dark.png) |

Manual visual inspection covered the light desktop, dark mobile, synthetic mobile proposal, unavailable voice and dark citation drawer. These screenshots do not establish backend behavior. All 23 current captures are inventoried by the evidence manifest, including the synthetic live-client confirmation capture.

## Remaining gates and phase handoff

Owner review is the next step. Available UI/client checks passed, and no new dependency or migration was introduced. The disclosed Phase 00 blockers remain: isolated PostgreSQL/pgvector/API integration and actual speech/physical device acceptance. Historical 50-case benchmark results remain unchanged, separate from UI fixture examples. No new ML improvement, measured confidence, live spending result or hosted capacity is claimed.

Before Phase 02 migrations or role acceptance, prepare a disposable PostgreSQL target with the existing private schema, required Supabase roles, pgvector, pg_cron prerequisites, migrations and synthetic corpus; run the complete original suite sequentially with controlled providers. Some tests mutate broad session state, so use neither the connected production demo nor its credentials. Do not silently waive a failing or unavailable gate.

Proposed next approved phase would add the minimum server-owned ticket lifecycle, role isolation, internal-note privacy, takeover/return-to-AI transitions and idempotent handoff. Browser role selection must not authorize anything. It needs additive reversible migrations and concurrency/privacy tests; none was implemented here.

Stop before Phase 02. No paid service, billing activation, source push, deployment, live model call, data reset, migration application or connected-resource mutation occurred. Changes remain local and uncommitted for review.
