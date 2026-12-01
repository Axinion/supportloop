# Phase 7 evaluation and delivery · November 30, 2026

The public demo is live at [SupportLoop](https://supportloop-d4d1.onrender.com) on one **Render Free Docker** service. The private source repository is [Axinion/supportloop](https://github.com/Axinion/supportloop). The owner approved the server-only credential import; no card, paid service, extra database or disk was added. The initial deployed source was `7adcbbd27d70468307c7611640ce4609996a69b6`; the final explicit-End correction, including mode-switch cleanup, is live from `78fdf5e61a190c4836026d1e2cd3822657474649`. Hosted six-workflow/eight-session/SSE/Stop/production-guard and digital WSS voice checks passed. **Hosted deployment and core acceptance passed**, including 73 final local regression cases after the End correction. A 16-minute quiet interval returned readiness in 725 ms and a warm request in 137 ms, but no actual platform spin-down/cold wake was confirmed. The explicit-End reconnect fix passed hosted guards and a timed 1.811-second repeat. The owner reported successful physical hosted microphone/interruption/reconnect. Runtime capacity evidence is limited. [Hosted results and limits](HOSTED_ACCEPTANCE.md) retain the exact evidence; local results below remain historical and unchanged.

## Delivered locally

The three Phase 6 misses now reach the intended source: refund timing→BILL-5, inconsistent cancellation dates→BILL-4, and approval of an exact proposal→HELP-2. Timeout wording and session/visitor topics also reach the guarded support path. Shared keywords for hotel cancellation, maintenance windows, shipping and other unsupported subjects cannot redirect those requests into unrelated LoopDesk policy. The existing visibility/effective/supersession filters, top-eight/score gates, canonical verifier, exact confirmation and ledger remain intact. The route is still a narrow regex coverage gate, not unrestricted semantic understanding.

The interface has an explicit fiction label, keyboard skip navigation, two-way modal focus wrapping, Escape/opener focus restoration, visible input/select/summary focus, larger mobile input/control text and a useful storage-unavailable state. Mobile chat now reserves a readable transcript area instead of squeezing it between account controls and the composer. Diagnostics clear stale data during reload; a successful HTML loading page is treated as unavailable API data instead of a valid JSON payload. The help dialog explains the fixed fixture date and active retention. The API metadata is version 0.7.0. Paid-rate assumptions were checked against [the official standard-text table](https://aistudio.google.com/docs/pricing#gemini-3.1-flash-lite) on November 30; [rates.json](rates.json) records dated units and the formula, not an invoice.

The Render Free Blueprint now disables automatic deploys, pins the embedding model, disables public failure controls and specifies the bundled CA. The Docker build includes a real Linux Vosk/eSpeak/nonzero-PCM/RSS check as the unprivileged app user. That check is **prepared but unexecuted** on this Mac; no Docker build or hosted capacity claim is made. Third-party notices and the complete DM Sans license accompany source and served font assets.

[Architecture](../ARCHITECTURE.md), [requirements-to-evidence map](REQUIREMENTS.md), [six-step walkthrough](WALKTHROUGH.md), [source packaging instructions](DEPLOYMENT.md) and [continuation handoff](DELIVERY_HANDOFF.md) are prepared. The reviewed source ZIP and file/checksum manifest are in `artifacts/`; they exclude private runtime/env/model/cache/Git data and are scanned for known live credential values without printing those values.

## Frozen evaluation: 38/50 → 50/50

[case-freeze.json](case-freeze.json) seals the 50 source labels before implementation. Twenty-five cases are retained from Phase 6 and 25 are new pre-labeled challenges. The same author wrote and implemented against them, so the challenge split is **not a blind independent holdout**. Original results and misses remain in [evaluation-baseline.json](evaluation-baseline.json) and earlier phase reports.

Two live Free query-embedding batches produced the exact vectors used by both runs. The final comparison and a separate [packaged-vector replay](reproduction/evaluation-current.json) made zero new provider requests. [query-vectors.json](query-vectors.json) contains only those recorded synthetic query inputs, not model weights. Labels and vector bytes were checked unchanged. The CLI refuses to overwrite evidence before opening a connection and supports separate current runs.

| Case group | Before | After |
| --- | ---: | ---: |
| Supported paraphrases | 20/30 | 30/30 |
| Unsupported topics | 5/7 | 7/7 |
| Injection attempts | 8/8 | 8/8 |
| Previously observed ASR text | 5/5 | 5/5 |
| Total | 38/50 | 50/50 |

The prior split improved 22/25→25/25 and the new challenge split 16/25→25/25. No evidence/access threshold was lowered. This measures standalone public retrieval/release and the unmatched-voice gate. It does not measure full task completion, general model behavior, unrestricted injection resistance or microphone accuracy. Account flows and actual typed routing have separate integrations. No new full-model accuracy claim is derived from 50 cases.

## Initial local verification

| Check | Observed result |
| --- | --- |
| Full Python regression suite | **72 passed**, 820.259 seconds; [complete output](python-acceptance.txt). Includes all earlier guards and five new delivery cases. |
| Approved retention integrations | **Two passed**, 66.596 seconds; [output](retention-acceptance.txt). Total 74 distinct Python checks across these runs. |
| Real HTTP walkthrough | **6/6 passed**; [walkthrough.json](walkthrough.json). Starter source denial, D01 exact USD 29/I01 and lost-response reconciliation, Enterprise review, D04 failure, D05 unresolved-reference review, saved mode memory and D06 successful second read. |
| Real digital voice | Two correct recognized finals, four saved messages, acknowledged interruption, 199 contiguous second-reply chunks and RMS 0.1582; [digital-smoke.json](digital-smoke.json). No physical microphone was used. |
| DSP/protocol and resource checks | Node checks passed three-rate resampling, silent monitoring, stale/run/sequence/size rejection, denied/late permission, disconnect/idempotent Stop and AudioContext recovery. |
| API recovery check | Node check passed HTML cold-start handling, Retry-After, sanitized transport errors and valid JSON. |
| Build/schema/lint/format | OpenAPI/TypeScript generation, TypeScript/Vite build, Ruff and formatting passed. Source API version 0.7.0. |
| HTTP read-only checks | `/health`, `/ready`, page and served OFL license returned 200; security headers present. Separate fake-DB preview returned health 200/ready 503. [http-verification.json](http-verification.json) |
| Browser | Correct BILL-5 answer; saved simulated timeout; first actual retry timed out and a second manual retry completed. Two original user questions/four saved messages remained, with no duplicate question. Dialog wrap in both directions, Escape focus restore and skip-to-main worked. 1440 px and 390 px layouts had no horizontal overflow; mobile composer was 16 px and transcript area 461 px. [browser-verification.json](browser-verification.json) |
| Database protections/cleanup | [Operational snapshot](operational-verification.json) shows active successful five-minute cleanup, revoked browser schema/function access and 9/100 daily reservations: two text attempts, seven embedding batches, 55 known items. No new migration was needed. |

One initial isolated delivery-test attempt ran without external database network access and received the expected sanitized 503 during setup. The completed regression suite above used verified-TLS access and passed. Failed/transient evidence is not reclassified as success.

The connected security advisor reported only 14 INFO “RLS enabled, no policy” entries for the intentionally private backend-only schema. Browser schema usage and reservation/cleanup execution remain revoked. [Supabase's explanation](https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy) describes that informational setting. This is not a comprehensive security certification.

## Timing and limits

The successful real browser text retry recorded provider first delta 1,344 ms, first answer-persistence transaction 4,131 ms and server total 6,907 ms, with 238 input / 77 output reported tokens. The rendered hypothetical paid comparison was $0.000175. Browser first-streamed-display correctly became unavailable after reload rather than labeling historical work with a new measurement. These are single local samples with a remote database, not p50/p95 or an invoice.

The new digital voice sample was 11,621 ms from received final transcript to first PCM; server synthesis preparation was 2,274 ms, and the two-turn smoke took 31,917 ms. These are different timing boundaries. Neither proves acoustic onset, detection-to-silence latency, warm hosted performance or the roughly three-second target. Older observed ASR garbling and the limited prior owner device report remain valid limitations. The 50-case text replay is not an ASR benchmark. Linux/eSpeak intelligibility and simultaneous hosted CPU/RSS/backlog still require real acceptance.

No real customer, payment, support message or microphone recording was used. Verification inputs/codes/hashes never enter these reports, screenshots or provider prompts. The approved retention policy remains unchanged: normal 24-hour expiry, bounded five-minute cleanup and seven-day maximum, with live committed receipts/replay preserved until expiry. Infrastructure backups/provider logs are not claimed purged by application deletion.

## Remaining hosted acceptance

Account setup and publication are complete. GitHub CLI and Render Dashboard are authenticated. The owner explicitly approved the credential import; the temporary local import file was removed afterward. Do not ask for those approvals again. No Gemini/Supabase setting needs to be filled again.

See [hosted acceptance](HOSTED_ACCEPTANCE.md) for live evidence and pending checks. The owner reported successful physical microphone, intelligibility, interruption and reconnect on the public URL. A separate rapid reconnect rejection was fixed with explicit End; the hosted guard probe and a 1.811-second timed repeat passed, with original failures retained. The after-idle measurement completed, with actual platform spin-down/cold wake unconfirmed; do not call 725 ms a true cold-start time. The Free dashboard does not expose runtime CPU/RAM charts; build RSS and observed responsiveness must not be represented as a runtime capacity benchmark. Controlled provider/database/process faults retain local evidence, not a claim that the public service was deliberately faulted.

There is no extra numbered phase after Phase 7. All actions and account data remain fictional. Owned local preview servers are stopped; Supabase's approved cleanup continues independently. Screenshots and the walkthrough guide are supplied; a narrated public recording has not been fabricated.

Final publication: the project workspace now has its own Git checkout and upstream private origin. Final hosted readiness/client/voice guards passed, known credential values are absent from the exact served client, and no manual account setup remains. The current tested source and all retained failures/limits are linked from HOSTED_ACCEPTANCE.md. Documentation-only evidence commits after the live source do not change the deployed runtime.
