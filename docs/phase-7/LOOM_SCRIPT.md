# Loom walkthrough script · target 7 minutes

Record your screen and webcam. Read the quoted narration naturally; do not read the action directions. Keep the app visible for most of the video. The timings include clicks, waiting, and speech playback.

## Before recording

Open https://supportloop-d4d1.onrender.com and wait until Session loaded. Use headphones, allow the microphone, and make one rehearsal. Open the repository README and docs/ARCHITECTURE.md in separate tabs. Close email, notifications, password managers, environment files and provider dashboards. Show only fictional details. Pause Loom before opening/entering a verification code, then resume after the card is closed. Do not show keys, cookies or verification inputs. Keep the webcam bubble clear of the composer, citations and tool inspector. Use a clean disposable demo session.

## 0:00–0:35 · Introduce the deployed product

Screen: show the live URL and app; briefly point to Chat, Voice, scenario selector and Inspect.

“Hi, I’m Mihir. This is SupportLoop, a deployed customer-support assistant for a fictional software company called LoopDesk. It combines live model chat, cited policy answers, multi-step account workflows and interruptible voice in one support workspace.

All accounts and actions in this demo are fictional. A refund here creates a simulated receipt; it never moves real money. I’ll show the working experience first, then explain the retrieval and guardrails behind it.”

## 0:35–1:15 · Prove real model streaming

Screen: stay in Chat. Send: Explain in about 80 words how a paper airplane stays in the air. Let the response stream. Open Inspect and show available latency/token/usage fields.

“This first question demonstrates the live Gemini text path. The response arrives through server-sent events, and the inspector shows recorded timing and provider-reported usage when available. The paid-rate figure is a hypothetical comparison, not a bill.

The server saves events with sequence numbers. If a reader disconnects, it can resume from its last cursor, while request IDs prevent a retry from duplicating the original question. The completed answer is stored in Postgres.”

## 1:15–2:15 · Show RAG and an unsupported request

Screen: send How long do I have to ask for a refund? Open BILL-5 v1; show the canonical seven-day passage. Close it. Send Does LoopDesk charge for shipping?

“Policy questions use a different, grounded path. This answer cites BILL-5, version one, and opening the citation reveals the exact approved passage. The standard refund window is seven days from the settled charge, inclusive.

The corpus contains twenty-four versioned policy sections. Retrieval combines vector similarity with English keyword search, after filtering visibility and applicable versions. Before release, the backend checks the canonical text, checksum, version and access permissions. Policy answers quote validated evidence rather than asking the model to invent policy wording.

Shipping is outside this fictional policy set. The assistant asks for clarification instead of inventing a shipping rule. The topic router and retrieval thresholds are intentionally limited heuristics; a retrieval score is not a calibrated probability of correctness.”

## 2:15–3:50 · Show the multi-step simulated refund

Screen: choose D01, Refund after cancellation. Confirm the scenario change if asked. Send I was charged after cancelling. Check my account and refund me. Pause recording for the dedicated verification card/input. Close the card and resume. Continue the account check. Open Inspect to show recorded tool steps. Review the proposal before clicking Confirm simulated refund. Show the receipt and reload once.

“Now I’ll demonstrate an account workflow. The assistant needs a fictional verification step before it can use private account facts. I’m completing that in the dedicated field; verification codes do not belong in chat or model prompts.

The workflow now checks identity, subscription and invoice facts, the contract, and the relevant support policies before proposing a refund. These are bounded, backend-enforced tool steps. The model cannot grant itself permission or authorize an action through prose.

Here is the exact proposal: Mira Vale, invoice I01, twenty-nine US dollars, with a version and an expiry. Nothing is committed until I explicitly confirm this proposal.

This creates one simulated receipt. Confirmation rechecks the facts and evidence, then commits the action, messages and events atomically. Retrying the same confirmation reconciles the existing receipt. It does not create another refund. Reloading preserves the result.”

If tool steps complete quickly, explain their recorded sequence in Inspect; do not pretend to be watching a slower live run.

## 3:50–5:05 · Demonstrate genuine voice and interruption

Screen: choose Voice → Start microphone. Say What is the refund window? Wait until speech is audible; while it is speaking, say What about the cancellation reference? Let the second turn finish or show its saved result. End voice, reconnect briefly, then End voice and return to Chat. Show saved turns and retained account context.

“Voice uses real microphone capture, streaming speech recognition and speech synthesis. Watch the partial and final transcripts and the input and playback waveforms.

I’m interrupting the spoken reply with another question. Playback stops, obsolete output is cancelled, and the next turn uses the same saved session. Interruption does not reverse an action that already committed.

The server only speaks approved, current policy or tool output. Voice cannot replace the visible refund-confirmation button. Ending voice releases local audio resources and explicitly asks the server to release its voice slot. A reconnect gets a fresh connection without replaying old audio. Returning to chat preserves the conversation.”

Allow real response time. If recognition is wrong, use Correct in chat and explain the limitation honestly. Do not claim an interruption before playback actually stops.

## 5:05–6:15 · Explain architecture, chunking and trade-offs

Screen: show README architecture/chunking sections and the architecture diagram, then return to the app.

“The frontend is React and TypeScript. One FastAPI service serves the client and API on the same origin, and Supabase Postgres stores sessions, receipts, events and pgvector embeddings. Gemini handles general text and embeddings; Vosk and eSpeak provide the hosted speech path.

Chunk boundaries follow authored policy sections, each capped at sixteen hundred characters. A clause stays together with its title, version, tier, effective dates and precedence. I embed the title, section, keywords and text at seven hundred sixty-eight dimensions. Checksums let ingestion reuse unchanged embeddings and replace the corpus atomically. This fits a small curated policy set; it is not a general document-ingestion system.

The main trade-off is control versus flexibility. Exact policy passages and a bounded tool state machine make citations and action permissions easier to inspect, but they limit open-ended policy conversations. Offline speech supports the zero-cost constraint, with recognition and compute limitations. Free hosting keeps the demo inexpensive, with shared quotas and possible sleep.”

## 6:15–7:05 · Recovery, validation and close

Screen: optionally show D06, verify off-record, then ask the same account question and show its recorded failed first read/successful second read. If time is short, show the tested evidence in README instead. Finish on the public app and repository links.

“D06 demonstrates bounded recovery: the first account read fails, a second attempt succeeds, and an action still requires confirmation. Development-only failure controls remain disabled in the public deployment.

The final Python regression suite passed seventy-three tests. Hosted checks also covered six workflows, owner isolation, streaming replay, Stop, voice interruption and reconnect. The fifty-case retrieval set passed fifty out of fifty after the changes, but it is a same-author development set, not an independent accuracy benchmark.

The limitations are documented: a small English recognizer, one simultaneous voice connection, free-tier limits, and no acoustic-latency or production-capacity guarantee. A sixteen-minute after-idle check succeeded, but actual platform spin-down was not confirmed, so I do not label that a measured cold start.

The repository includes the source, environment example, architecture, setup and evaluation evidence. The live URL is ready to try. Thanks for watching.”

## Recording and submission checklist

- Keep the finished video between five and eight minutes; aim for roughly seven.
- Show screen plus webcam and capture both your microphone and the app's audible output. Review playback to verify both are audible.
- Show an actual streamed response, citation opener, multi-tool proposal/explicit confirmation, audible interruption and saved cross-mode context.
- Pause recording for code entry. Never display .env, keys, cookies or private dashboards.
- Review the full recording before sharing. Ensure its sharing setting lets the intended reviewer watch it.
- Add the real Loom URL to the README deliverables table and submit it with the repository and live app links. A script is not the recording.
