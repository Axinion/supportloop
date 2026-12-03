# Loom walkthrough · five-minute cap

Target: 4:50, leaving ten seconds before the five-minute limit. Read only quoted narration and the specified prompts. Screen actions and real response waits are included in the timings. Rehearse once with a stopwatch; shorten commentary rather than rushing the live voice demonstration.

## Prepare before recording

- Warm the public app until Session loaded. Use headphones, webcam and a short audio check that captures both your microphone and app playback.
- Keep the webcam bubble clear of the composer, citation and inspector.
- Have the README architecture section open in another tab.
- Prepare completed D02 Enterprise review and D06 retry results in separate tabs during rehearsal. At 4:15, identify them as prepared results, not live execution.
- Start the main demonstration with a fresh D01 session. Copy the prompts below somewhere outside the recorded window.
- Pause recording for verification-card/code entry and tab setup; resume with the code card closed. Never show .env, keys or cookies.
- While the app microphone is active, say only the two voice prompts. Narrate before starting it and after ending it so narration is not treated as a support question.

## 0:00–0:20 · Introduction

Screen: show the live app and URL.

“Hi, I’m Mihir. This is SupportLoop, a deployed customer-support assistant combining streaming chat, cited policies, multi-step tools and interruptible voice. All accounts and actions are fictional. A simulated refund records a receipt; it never moves real money.”

## 0:20–0:45 · Live model chat

Send: Explain in 40 words how a paper airplane stays in the air.

Screen: show streaming text, then briefly open Inspect. Close it with × or Escape before the next question.

“This is a live Gemini response streamed through server-sent events. Inspect shows recorded latency and provider-reported usage. Sequence numbers support replay after disconnect, and request IDs prevent duplicate submissions. The paid-rate estimate is a hypothetical comparison.”

## 0:45–1:25 · RAG and guardrails

Send: How long do I have to ask for a refund?
Open BILL-5 v1, show its passage, then close it.
Send: Does LoopDesk charge for shipping?

“Policy answers use approved evidence. This citation opens the exact versioned passage defining the seven-day inclusive refund window.

Retrieval combines vector and keyword search after permission and version filters. Release checks canonical text, checksums and access. Shipping is outside the corpus, so the assistant clarifies instead of inventing a rule.”

## 1:25–2:35 · Multi-step tools and explicit confirmation

Stay in D01. Send: I was charged after cancelling. Check my account and refund me.
Pause recording for the dedicated verification field; close the code card, resume, and continue the account check. Show tool steps in Inspect, close Inspect, confirm the exact proposal, and show the receipt.

“This account workflow requires verification through a dedicated field; codes stay out of chat and model prompts.

The backend checks identity, subscription and invoice facts, the contract, and support policies before proposing an action. These are bounded tool steps with enforced prerequisites.

The proposal identifies Mira Vale, invoice I01, twenty-nine US dollars, a version and an expiry. I explicitly confirm it here.

The server rechecks the proposal and commits one simulated receipt atomically. Retrying the same confirmation reconciles that receipt instead of issuing another refund.”

Do not reload here if it would consume the voice segment's time. Saved state is shown after voice.

## 2:35–3:35 · Real voice and interruption

Before starting the app microphone, say:

“Now I’ll demonstrate microphone capture, transcription and interruption using the same saved session.”

Choose Voice → Start microphone. While the app microphone is active, say only:

1. “What is the refund window?”
2. Once its reply is audible, speak over it: “What about the cancellation reference?”

Let the second transcript and reply appear. End voice, return to Chat, and show the saved turns. Do not spend the segment listening to an entire long spoken answer.

After ending the app microphone, say:

“Speaking over the reply stopped playback and cancelled obsolete output. Both turns remain in chat with the account context. Voice speaks approved policy or tool output and cannot replace explicit action confirmation.”

Only say playback stopped if you actually observed it. If recognition fails, briefly show Correct in chat rather than claiming success. Preserve real response time; pause between segments if needed.

## 3:35–4:15 · Architecture, chunking and trade-offs

Screen: README architecture and chunking sections.

“React and TypeScript connect to FastAPI on one origin. Supabase Postgres stores sessions, receipts, events and pgvector embeddings. Gemini handles text and embeddings; Vosk and eSpeak handle speech.

The corpus has twenty-four authored policy-section chunks, capped at sixteen hundred characters, with version, tier and effective-date metadata. Embeddings use seven hundred sixty-eight dimensions; checksums reuse unchanged chunks.

Exact evidence and bounded tools improve inspectability, with less conversational flexibility. Offline speech and free hosting bring recognition, concurrency and availability limits.”

## 4:15–4:35 · Escalation and recovery

Screen: prepared D02 review and D06 tool retry results, clearly identified as completed rehearsal runs. Do not open their code cards on camera.

“These are completed rehearsal runs. D02’s Enterprise contract routes the case to specialist review instead of an automatic refund. D06 records a failed first read and a successful bounded retry. Neither path bypasses the confirmation and authorization rules.”

## 4:35–4:50 · Validation and close

Screen: public repository and live-demo links.

“Seventy-three Python tests passed. The fifty-case retrieval set is a development benchmark, not independent accuracy evidence. The public repository contains source, setup, architecture and documented limits. The live demo is ready to try. Thanks for watching.”

## Timing fallback

If behind schedule, shorten the architecture narration and show the README diagram. Preserve actual streaming, the citation opener, the tool proposal/confirmation, and audible interruption. Omit extra reload/reconnect demonstrations and long Inspector tours. Keep prepared escalation/recovery outcomes labelled as prepared results. Never imply an unshown or failed action succeeded.

Review the final video: screen plus webcam visible, your voice and app audio audible, no code/credential exposure, and duration under the five-minute cap. Provide its viewable Loom URL to finish the README and submission packet.
