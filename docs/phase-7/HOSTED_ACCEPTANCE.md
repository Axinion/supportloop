# Hosted acceptance · November 30, 2026

Public app: [SupportLoop](https://supportloop-d4d1.onrender.com). Private source: [Axinion/supportloop](https://github.com/Axinion/supportloop). One Free Docker service in Oregon, one worker, automatic deployments off. Live deployment `dep-dc7024ifngtc73aber3g` uses source `7adcbbd27d70468307c7611640ce4609996a69b6`. This is the initial live application. A subsequent explicit-End reconnect fix is prepared and must be deployed/verified separately.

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

## Remaining measurements and limits

- The actual idle spin-down/wake measurement is pending. Render describes 15-minute idle sleep and roughly a minute to wake; those descriptions are not app measurements.
- Three rapid-close voice-guard attempts were rejected on reconnect. A fresh-owner diagnosis rejected reconnect at 2448 ms and accepted it at 15250 ms. The second retained safe metadata identifies reconnect HTTP 403. The first connection was still finishing cleanup in the server log. Waiting for the complete interruption/session acknowledgement still reproduced the rejection. A fix now sends an explicit End control before socket cleanup; post-fix deployment/verification is pending. Preserve every earlier failure regardless of the subsequent outcome.
- Runtime CPU/RAM charts are unavailable on the Free plan. No paid upgrade was attempted. Build RSS and responsive HTTP do not establish runtime peak RSS, sustained load capacity or production reliability.
- Controlled provider/database/process failures retain scoped local evidence. The public database/project has not been deliberately paused, and no hosted provider-outage or process-crash drill is claimed.
- ASR is a small US-English model; earlier misrecognitions remain limitations. One fast hosted digital sample does not establish p50/p95, acoustic onset or detection-to-silence targets.
- No narrated screencast or general security/accessibility certification is claimed. All account data and refunds/reviews are fictional; real payments and external support messages remain outside scope.
