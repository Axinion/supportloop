# Phase 5 live voice · November 29, 2026

The local continuous voice path is implemented. The owner reported that both device-test turns and interruption worked. The observed transcript also contained several recognition errors before a correctly recognized cancellation-reference question. Those errors are a recorded limitation, not evidence of reliable first-attempt accuracy. Public voice deployment remains unverified.

## Implemented path

The browser acquires a microphone only after Start microphone and the user's browser grant. An AudioWorklet downsamples the actual input rate to 16 kHz mono PCM16 and emits 100 ms binary frames. Real RMS histories and meters show input and playback signal. Synthetic testing is explicitly labeled and available only when development controls are enabled.

A same-origin WebSocket checks Origin, the HttpOnly owner cookie, expiry and voice mode before accepting one recognizer. The connection receives a new database-backed voice lease. Mode/reset invalidation closes the old connection; every turn reservation and speech release checks that lease. Vosk produces replaceable partial transcripts. Only recognized final text receives a server-assigned turn UUID and enters the shared durable run engine. A repeated reservation of that UUID returns the same run and user message.

Policy and account runs use the existing authorized evidence and tool guards. Unmatched voice phrases now take a deterministic repeat/clarification path without a text-model or embedding request. This was added after the physical check exposed misrecognitions being routed into general chat. General-purpose questions remain available through typed chat. A legacy model result cannot be passed directly to voice synthesis; its audio path produces only a fixed explanation of the supported voice scope.

Completed, released policy/tool text is checked again against current session permissions and source versions, then synthesized. macOS uses its existing local voice; the prepared Linux image uses eSpeak NG. Speech is returned as tagged PCM chunks with epoch, run UUID and sequence. The browser rejects stale, mismatched or gapped chunks and schedules them through Web Audio. There is no raw model-generated policy audio, and no permanent provider key reaches the browser.

Speech onset or Stop response silences and disconnects queued playback locally, increments the audio epoch and cancels obsolete backend work. End voice releases tracks, worklet, context, queued sources, timers and socket. Mode changes silence locally before the HTTP mutation, while deferring socket closure until that mutation resolves to avoid a cancellation/version race. Reconnect is user initiated and reloads canonical context; old replies are not automatically replayed.

Recognized voice messages, verified facts and receipts survive reload/mode changes. A still-valid exact refund proposal can cross modes, with confirmation rebound to the new mode/version. Changed facts/evidence or expiry invalidate it. Confirmation still requires the visible exact-action button; speech cannot confirm a refund or verify an identity code. Code/password phrases are redirected to the dedicated field rather than submitted as voice turns.

## Bounds and storage

- One speech connection/recognizer per single-worker service, up to 60 seconds per connection and 20 seconds without an input frame.
- Input frames contain a four-byte epoch plus at most 3,200 PCM bytes. A wall-clock byte allowance permits bounded network jitter and rejects accelerated input. Controls are limited to 1,024 characters and 120 messages per connection.
- Audio upload stops if the browser's queued network data exceeds 64 KB. Output is capped to 40 seconds and a bounded PCM frame format. A long or failed synthesis returns an understandable text fallback.
- The existing session/run, tool-step, provider-dispatch and embedding quotas still apply. Confirmed mutations remain ledger-bound and survive cancellation.
- Raw microphone audio is processed only in memory. Recognized final text is persisted like chat. Only synthesized approved output uses a disposable local WAV on macOS, deleted on success/error/cancellation. No microphone recording is saved.
- The model is pinned to 14 file checksums from the verified Phase 0 model. The installer reuses a local copy or downloads the official small English archive with size/path/checksum checks. A persistent local copy is prepared under .local/speech; the Linux image prepares its own model asset.

## Verification evidence

| Check | Result |
| --- | --- |
| Earlier suites | All 42 account, grounding, provider, run and HTTP session cases passed after integration. |
| New Python voice checks | Twelve distinct cases passed across the nine-case initial run and targeted additions. They cover Origin/owner/mode rejection, one recognizer, malformed/stale PCM, final-turn deduplication, approved output, mode-bound proposal confirmation, reset revocation, real local synthesis, repeated cancellation during reservation, worklet/permission policy, and safe unmatched-speech fallback. |
| Client audio checks | Node checks passed at 16 kHz, 44.1 kHz and 48 kHz input rates, with ten correctly sized frames/second, silent microphone monitoring, and stale/run-mismatched/gapped/oversized output rejection. |
| Real digital voice smoke | Synthesized input passed through real Vosk, two free query embeddings, canonical policy release, actual local synthesis and the WebSocket. Four distinct partial variants and two correct final transcripts were observed; four canonical messages were saved. Interruption was acknowledged and a second reply completed with 199 contiguous PCM chunks, RMS 0.1582. See digital-smoke.json. |
| Timing sample | First final-transcript receipt to first PCM at the smoke client was 10,177 ms; the two-turn test took 30,183 ms. The final reply's recorded preparation/revalidation was 3,756 ms and its PCM duration was 19,881 ms at 16 kHz. These are single local samples with a remote database, not p50/p95 results. |
| Browser synthetic path | Worklet input, recognized text, first scheduled audio and interruption were observed in the app. One displayed speech-request-to-scheduled-audio sample was 4,900 ms. The final responsive view was 502 pixels wide with no horizontal overflow. Queue-clear timing was a local function measurement, not acoustic onset-to-silence latency. |
| Human device check | The owner reported “Both turns and interruption worked.” The observed UI showed the cancellation-reference transcript and saved cited answer, with microphone off afterward. Earlier refund-window attempts were misrecognized; a playback-unavailable notice also remained visible at the end. Device/browser hardware details were not supplied. This is a limited user-reported device check, not a broad accuracy or hardware benchmark. |
| Build/database | OpenAPI/TypeScript generation, production build, Ruff, formatting and dependency checks passed. Six checked-in migrations are applied. The advisor returned the same twelve private-table INFO notices and no warnings/errors. A scan of 52 source, generated, corpus and documentation files found no configured provider key or database URI. |

The browser initially failed to load the worklet because only /assets had been served by FastAPI. An explicit worklet route was added and tested. The old microphone-denying response policy was changed to user-granted same-origin microphone access and covered by a regression. The cross-mode confirmation change retains the exact payload rather than editing historical runs.

Repeated cancellation during an in-flight database reservation is reconciled to the exact resulting run before shutdown returns. This prevents a disconnected voice task from leaving an orphaned pending run after its thread commits.

## Measurement meaning and remaining limits

The first-audio browser value is the client's request-to-scheduled-start estimate. It includes the scheduled AudioContext offset, but cannot prove the hardware's first audible sample. Browser timings are client reported. Preparation timing includes synthesis and the subsequent authorization/evidence recheck; it excludes later persistence and wire delivery. Recognition endpointing, acoustic interruption, OS output buffering and human intelligibility have not been benchmarked statistically.

The warm voice target of roughly three seconds is not established by these samples. The small US-English recognizer can mishear the owner's speech and require repetitions. Unknown voice input now asks for a repeat without unverified model prose; typing in chat is the correction path. Earlier misrecognized messages remain as truthful conversation history. The final fallback fix was tested deterministically after the device check; the owner has not repeated a physical check of that fallback.

An audio interruption after a text answer completes is recorded in voice metrics; the already completed text stays saved. Cancelling an in-progress run retains the released partial text as interrupted. An already committed simulated refund/review cannot be undone by Stop. A speech failure or duration limit leaves the approved text readable.

The macOS synthesizer passed locally. Linux/eSpeak NG, Docker image build, hosted CPU/backlog/memory/cold-start behavior and hosted HTTPS/WSS still need acceptance on the actual authorized host. No Render workspace or source repository is connected. No paid speech service, billing activation or new account setup was needed.

The seven-day cleanup job, broader public-demo abuse controls, complete speech metrics distribution, accessible error recovery polish and a wider recognition evaluation remain Phase 6/7 work. Full project completion still depends on hosted delivery and final evaluation.

## References and continuation

[Voice architecture](../decisions/0001-stack-and-voice.md), [Vosk installation](https://alphacephei.com/vosk/install), [Vosk model source](https://alphacephei.com/vosk/models), [AudioWorklet](https://developer.mozilla.org/en-US/docs/Web/API/AudioWorklet), [eSpeak NG](https://github.com/espeak-ng/espeak-ng), and [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security). [Advisor explanation](https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy).

[Phase 6 continuation](PHASE_6_PROMPT.md). Begin it only when the owner requests it.
