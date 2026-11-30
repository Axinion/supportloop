# Hosted acceptance · November 30, 2026

Public app: [SupportLoop](https://supportloop-d4d1.onrender.com). Private source: [Axinion/supportloop](https://github.com/Axinion/supportloop). One Free Docker service in Oregon, one worker, automatic deployments off. Current live deployment `dep-dc70b1l9fdbs738eh7r0` uses source `fe87002fcdf4f87be8cdf08405263da7d754c658`. The initial deployment/evidence used source `7adcbbd27d70468307c7611640ce4609996a69b6`; all original evidence is retained.

The owner approved importing the existing Supabase Session-pooler connection and Gemini key to this service. The temporary local import copy was removed afterward. The Hobby workspace showed no card on file, $0 accrued charges, 0.53/750 free hours, 1/500 pipeline minutes and 0/5 GB bandwidth before deployment. No payment method, billing activation, paid compute, extra service, disk or database was added. Existing Gemini/Supabase Free settings remain in use. Free allowances are shared with other apps and service suspension remains possible.

## Observed checks

| Check | Result and scope |
| --- | --- |
| Real Linux build | Vosk small-en-us-0.15 and eSpeak NG passed as the unprivileged image user. Model load 332 ms; nonzero 144,398-byte PCM; build check peak RSS 191.8 MiB. This is build memory, not runtime peak memory. |
| HTTPS readiness/static files | `/health`, `/ready`, page and font license returned 200. Security headers present; the initial readiness sample was 138 ms. |
| Six hosted workflows | 6/6 passed: public GUIDE-1, Starter restricted 404, D01 exact USD29/I01 with duplicate confirmation returning one action, D02 contract review, D04 failed identity, unsupported clarification, D05 review, shared mode memory and D06 second-read recovery. Production failure injection stayed disabled. |
| Session acceptance | All eight existing real HTTP/database session tests passed in 14.071 seconds against HTTPS. Includes two-owner isolation, save/reload, concurrent retries, versions, reset, sources, origins and own-session expiry. |
| Real Gemini SSE | One actual `gemini-3.1-flash-lite` response: first two delta arrivals 3451/3452 ms, contiguous replay after reader disconnect, exactly two saved messages. Provider TTFT 3137 ms; total 3980 ms; 165 input/162 output tokens. Hypothetical paid comparison $0.00028425 is not a charge. |
| Exact-run Stop | Active run cancelled from `run.started`; contiguous cancelled replay. Foreign read/replay/cancel returned 404. Replaying the old Stop preserved a later completed run. |
| Production guards | Secure, HttpOnly, SameSite=Lax cookie flags confirmed without logging the value. Foreign mutation Origin rejected with 403; development failure control rejected with 403. |
| Actual digital WSS speech | Two recognized “what is the refund window” finals, four saved messages, interruption acknowledgement, 271 contiguous second-reply PCM chunks and RMS 0.0882. Final transcript receipt to first PCM 1348 ms; synthesis preparation 469 ms; probe total 11,457 ms. No physical microphone was used by this probe. |
| HTTP during digital voice | Four readiness samples returned 200 in 181/157/106/108 ms. One recognizer plus HTTP worked in this sample; this is not a multi-user capacity benchmark. |
| Physical hosted device | Owner reported both questions recognized, audible/intelligible Linux voice, interruption stopping playback, reconnect without old audio and retained conversation. This is a user report, not independently recorded acoustic timing. |
| Browser | Public refund-window paraphrase produced BILL-5 v1 and its canonical source opener. At 390 px, document width was 390 px and composer text 16 px. Hosted screenshots are retained. |
| Cleanup | Approved five-minute Supabase Cron job active; recent execution succeeded. Preflight quota was 9/100 combined dispatches; post-acceptance usage must be read separately. |

Evidence is retained under [hosted/run-1](hosted/run-1/deployment.json), including separate local-versus-hosted results. The local 50-case evaluation, 74 Python checks, failure-injection and outage evidence remain unchanged. New hosted checks clean up only their own fictional sessions; provider usage reservations remain counted.

## Reconnect correction and final verification

The browser now sends `{"type":"end"}` before closing the socket. The server finishes owned cancellation/cleanup and releases its singleton slot without depending on a proxy forwarding the close frame promptly. One new backend acceptance check verifies fresh connection and retained memory; the browser resource check verifies one End message before idempotent cleanup. Build, Ruff, formatting and DSP/resource checks passed. The complete local Python regression passed all 73 cases in 822.200 seconds during the real quiet interval, separately from hosted checks. The owned local test API was stopped afterward. The original two retention integrations remain valid retained evidence; they were not re-run for this voice-only correction.

A second real digital voice run against the corrected deployment passed both finals, interruption, four saved messages and 271 contiguous chunks. Final-transcript-to-first-PCM was 1843 ms, synthesis preparation 422 ms and total probe time 11,283 ms. These are single synthetic samples, not acoustic benchmarks. [Post-fix evidence](hosted/run-2/deployment.json) and [reconnect timing](hosted/run-2-timing/voice-guards.json) are separate from the initial results.

The frontend mode-switch suspension path also sends End before deferred socket closure. Its fake browser resource check and build passed; final deployment is pending.

## Remaining measurements and limits

- A real 960-second agent quiet interval completed. First request to readiness was 725 ms (HTTP 200 JSON; request itself 629 ms), followed by a 137 ms warm request. Render logs did not confirm a new shutdown/startup, so actual platform spin-down and a true cold wake remain unconfirmed. These values are after-idle measurements, not a cold-start guarantee. Render describes 15-minute idle sleep and roughly a minute to wake; those descriptions are not app measurements.
- Three rapid-close voice-guard attempts were rejected on reconnect. A fresh-owner diagnosis rejected reconnect at 2448 ms and accepted it at 15250 ms. The second retained safe metadata identifies reconnect HTTP 403. The first connection was still finishing cleanup in the server log. Waiting for the complete interruption/session acknowledgement still reproduced the rejection. The deployed fix sends an explicit End control before socket cleanup. The same hosted guard probe now passes: second recognizer, foreign Origin and missing owner remain rejected; saved memory survives and no old audio/event appears in a 500 ms observation window. A timed repeat was ready to reconnect in 1811 ms including the guard requests. A post-fix probe first timed out waiting five seconds for the proxy close handshake; the corrected probe uses the browser’s End-then-close sequence instead. That test failure is also retained. Preserve every earlier failure; the slot/owner/Origin/lease/action gates were not relaxed.
- Runtime CPU/RAM charts are unavailable on the Free plan. No paid upgrade was attempted. Build RSS and responsive HTTP do not establish runtime peak RSS, sustained load capacity or production reliability.
- Controlled provider/database/process failures retain scoped local evidence. The public database/project has not been deliberately paused, and no hosted provider-outage or process-crash drill is claimed.
- ASR is a small US-English model; earlier misrecognitions remain limitations. One fast hosted digital sample does not establish p50/p95, acoustic onset or detection-to-silence targets.
- No narrated screencast or general security/accessibility certification is claimed. All account data and refunds/reviews are fictional; real payments and external support messages remain outside scope.
