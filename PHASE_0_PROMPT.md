# SupportLoop Phase 0 Agent Prompt

Copy the prompt below into a new coding-agent chat. Provide `PROJECT_HANDOFF.md` in that chat or make it available in the workspace. This prompt authorizes Phase 0 work only; it does not claim that any provider account or deployment already exists.

```text
You are working on SupportLoop, a fullstack customer support AI agent with streaming chat, live voice, grounded support answers, mock account/action tools, shared session memory, and observability.

Execute Phase 0: feasibility, scope, and architecture validation. Do the work and produce reviewable artifacts. Do not stop at another high-level plan, and do not begin full product implementation.

FIRST READ

1. Read PROJECT_HANDOFF.md in the project root in full. If it is not available, ask me to provide it before making dependent architecture decisions.
2. Read applicable repository instructions and inspect the actual workspace. The intended workspace is /Users/mihirpandya/Desktop/code/Task-loopp, but use the current environment if this project has been moved.
3. Read existing docs/phase-0 files and reuse valid evidence rather than restarting completed work.

OBJECTIVE

Determine whether we can build and publicly deploy the required project with $0 in new spending, identify the actual constraints, select a feasible architecture, and prove the riskiest integrations with minimal disposable or reusable probes.

The end product must meet these requirements:
- React or Next.js UI with streamed chat and real backend step updates.
- Live voice with continuous audio, real waveforms, partial/final transcripts, and interruption handling.
- Node.js or FastAPI backend with vector retrieval over support policies.
- Grounded answers and clarification/escalation when evidence is inadequate.
- An adaptive loop chaining at least three mock tools, including identity, subscription, contract, document retrieval, and a simulated action.
- Persistent memory across chat and voice.
- A collapsible drawer with sanitized prompt traces, latency, usage, and estimated cost.
- Graceful behavior for timeouts, rate limits, and tool failures.

CONSTRAINTS

- Spend no money. Do not activate billing, attach a payment method, buy credits, upgrade a plan, or start a trial that may charge automatically.
- Existing paid account access is not authorization to incur charges.
- Never expose permanent provider keys, privileged database credentials, session secrets, or raw environment-file contents in reports, chat, logs, browser code, or committed files.
- Use fictional customers and synthetic policies only.
- Use official current documentation for provider claims. Record URLs and the date checked. Do not assume a familiar model, quota, or hosting offer still exists.
- Do not create accounts, accept new service terms, or publish externally unless those actions are already authorized in the session. Prepare the exact configuration and identify the smallest missing account action when necessary.
- Use existing authorized credentials and deployments if available. Do not ask me to paste secrets into chat; point to a local environment variable or provider settings flow instead.
- Do not create a new chat, delegate to subagents, or build unrelated features.
- Continue independent work if credentials or account access are missing. Report missing access honestly and ask only focused questions whose answers are necessary.

DEFAULT STACK TO EVALUATE

- React + Vite + TypeScript, Tailwind CSS, shadcn/ui.
- Node.js + Fastify + TypeScript.
- A custom typed state machine for the agent.
- Fetch-based SSE for chat and backend progress.
- Web Audio API and WebSockets for voice.
- A Gemini text model with actual free-tier access.
- Gemini Live as the first native voice candidate.
- Gemini embeddings with actual free-tier access.
- Supabase Postgres + pgvector for vectors and persistent state.
- Render static frontend plus one free backend service.

Treat these as defaults. Replace a component if current terms, account access, quotas, grounding control, or resource limits make it unsuitable. Prefer one backend and one database. Do not introduce services just for architectural appearance.

WORK TO PERFORM

1. Inspect the environment
   - Identify existing source, instructions, runtimes, package managers, deployment configuration, and relevant credential variable names without printing values.
   - Check only task-relevant configuration; do not scan unrelated personal credential stores.
   - Record what can run locally and what requires account access.

2. Create a requirements and acceptance matrix
   - Map every assignment item to a planned implementation, a Phase 0 probe where relevant, and final observable acceptance evidence.
   - Separate required features, labeled fallbacks, optional improvements, and deferred production concerns.
   - Define the six demo scenarios from the handoff.

3. Verify the $0 infrastructure proposal
   - Check current official docs for model streaming, structured tool calls, embedding compatibility, voice support, transcription, interruption, and session limits.
   - Check account-specific access and quotas where credentials permit. Documentation alone does not prove account access.
   - Check hosting SSE/WebSocket support, resource limits, cold starts, ephemeral storage, outbound connectivity, usage caps, and possible overage billing.
   - Check database vector support, capacity, connection limits, inactivity pausing, retention, and billing requirements.
   - Record data-use implications and keep all probes synthetic.
   - Produce a zero-cost operating plan with provider controls and application limits. Do not claim application limits alone prevent every provider charge.

4. Build minimal integration probes
   - Keep probes under scripts/phase-0 or another clearly scoped location. Do not scaffold the complete product.
   - Text probe: make a real authorized free-tier request, observe incremental streaming, and record elapsed time and usage availability.
   - Tool probe: verify that the selected text model can produce a structured tool request and consume a synthetic tool result. No real customer actions.
   - Retrieval probe: embed a tiny synthetic corpus and a question, store/query vectors in the selected database when available, and show retrieval plus source metadata. Record model and dimensions.
   - Voice probe: verify actual microphone/audio behavior when tools and access permit, including input/output audio, transcripts, and interruption. A provider connection by itself does not prove barge-in or live browser audio.
   - Hosting probe: test streamed events and a WebSocket through an existing authorized deployment when available. Local success is not evidence that the hosted path works.
   - Record cancellation behavior, errors, and resource concerns. Clean up temporary processes and audio capture after probes.
   - If live access is unavailable, provide executable probes and their configuration instructions. Clearly mark them unexecuted. Mocks and prerecorded results do not count as live success.

5. Decide the voice and grounding architecture
   - Compare native audio through a backend gateway with a cascaded streaming STT -> shared support agent -> TTS path.
   - Explain how support facts and account actions remain governed by the same backend in both modes.
   - Explain exactly when policy answers are verified before text display or speech playback.
   - Do not treat prompt instructions as an enforceable guarantee that a native voice model will never speak an unsupported claim.
   - If native audio cannot provide sufficient response control, evaluate a free cascaded path or identify the unresolved gap.
   - Specify ownership of transcripts, canonical messages, turn IDs, cancellation, queued audio, and stale-event rejection.
   - Distinguish genuine live voice from a fallback using recorded clips or browser dictation.

6. Specify the initial product scenario
   - Write a small synthetic policy sample and describe the Starter, Pro, and Enterprise fixtures.
   - Define an eligible refund, a contract-restricted case, failed verification, an unsupported question, mode switching/interruption, and a controlled upstream failure.
   - Define a demo verification challenge and exact-action confirmation without claiming production identity verification.
   - Keep each visitor's mutable demo state isolated.

7. Record decisions and readiness
   - Select the stack and explain any departures from PROJECT_HANDOFF.md.
   - Identify the smallest next implementation slice for Phase 1.
   - Give a realistic remaining effort range and the main uncertainty drivers.
   - Update proposal details in the handoff only when new evidence warrants it; preserve the user's requirements and $0 constraint.

REQUIRED ARTIFACTS

Create these files, adjusting names only if the repository already has a better established convention:

- docs/phase-0/FEASIBILITY_REPORT.md
  Include the selected stack, costs and quota constraints, voice decision, account prerequisites, blockers, acceptance matrix, risk mitigations, and readiness verdict.

- docs/phase-0/EVIDENCE.md
  For each check, include status, date, official source or executed command, sanitized result, and remaining limitation. Use distinct statuses: VERIFIED LIVE, VERIFIED LOCAL, DOCUMENTED ONLY, BLOCKED, FAILED, and NOT TESTED.

- docs/phase-0/SCENARIOS.md
  Describe the initial policies, fictional customers, expected tool paths, expected outcomes, and six final demo scenarios.

- docs/decisions/0001-stack-and-voice.md
  Record the selected stack and voice approach, alternatives considered, evidence, grounding guarantees and limits, and consequences.

- docs/phase-0/PHASE_1_PROMPT.md
  Write a self-contained next-agent prompt grounded in actual Phase 0 results. Include prerequisites and blockers rather than assuming they are solved.

- scripts/phase-0/
  Add only the minimal useful probes, dependencies, and run instructions. Avoid creating source files that pretend to be a production app.

- .env.example
  List the required configuration names with empty or obviously fake values. Never populate it with actual secrets.

If a live capability cannot be tested, the report and continuation prompt are still required. Clearly distinguish implemented probes from successful external verification.

READINESS RULES

- GO: the critical selected integrations, including the hosted transport path and real voice behavior, have been demonstrated with available authorized access, and the $0 operating conditions are understood.
- CONDITIONAL GO: independent work can proceed, but specified integration/account checks remain unverified. State which Phase 1 work is safe and which work depends on resolution.
- NO GO FOR CURRENT STACK: a necessary capability is unavailable under the $0 constraint or cannot meet the requirement. Identify a feasible alternative if one exists.

Missing account access does not automatically make the entire project impossible. It also does not justify a full GO verdict.

COMPLETION RESPONSE

Return a concise summary containing:
1. The readiness verdict and selected stack.
2. Links to the generated artifacts.
3. What was actually tested and the results.
4. Any exact user action needed, why it is necessary, and the independent work already completed.
5. The next recommended step.

Do not claim to have built or deployed the product during Phase 0. Do not begin Phase 1 until requested.
```
