# SupportLoop · submission packet

## Links

- Source: https://github.com/Axinion/supportloop
- Live application: https://supportloop-d4d1.onrender.com
- Loom (5–8 minutes, screen + webcam): **Pending actual recording URL**
- Recording script: [Timed narration and screen actions](docs/phase-7/LOOM_SCRIPT.md)

The source repository is private. Evaluator access must be arranged before submission; its URL does not grant access. Do not publish credentials or change repository visibility without the owner's explicit choice.

## Project description

SupportLoop is a deployed fictional customer-support workspace with streaming model chat, inspectable policy citations, bounded multi-step account tools and interruptible voice. React/TypeScript and FastAPI share one origin; private Supabase Postgres stores sessions, replay events, pgvector policy embeddings and simulated receipts. Gemini supplies general text and embeddings; Vosk/eSpeak provide the hosted speech path.

Policy chunks follow 24 authored semantic sections with version/tier/effective-date metadata. Permission-filtered hybrid retrieval and canonical passage/checksum verification gate release. Account tools enforce identity and contract prerequisites; an exact, expiring proposal requires explicit confirmation before an idempotent simulated action. No real funds move.

## Delivered engineering checklist

- [x] Full source, pinned dependencies and .env.example; private settings excluded.
- [x] README covering architecture, chunking, setup and key trade-offs.
- [x] Working public application and verified Render live deployment.
- [x] Real Gemini SSE, durable replay, exact-run Stop and owner isolation.
- [x] Six hosted workflows, simulated refund confirmation/replay and restricted-source checks.
- [x] Actual Linux speech, digital interruption/reconnect guards and owner-reported physical device acceptance.
- [x] Final 73-case Python regression pass; browser resource/build/lint/format checks.
- [x] Measured results, retained failures, evaluation and limitations documented.

## Remaining submission checklist

- [ ] Record a real 5–8 minute Loom with screen and webcam; verify microphone and application playback are both audible.
- [ ] Set recording access for the intended reviewer and supply the actual viewable URL.
- [ ] Add that URL to this packet and the README deliverables table.
- [ ] Arrange evaluator access to the private repository, or explicitly choose to publish its reviewed source.
- [ ] Submit the repository, application and Loom links to the intended submission destination.

## Evidence and limits

[Hosted acceptance](docs/phase-7/HOSTED_ACCEPTANCE.md) records exact builds and checks. The 50/50 retrieval result is a same-author development set, not an independent accuracy benchmark. Voice timing samples are synthetic protocol measurements, not guaranteed acoustic latency. One voice stream plus responsive HTTP does not establish sustained capacity. Actual platform spin-down/cold wake was not confirmed during a 16-minute agent quiet interval. No narrated recording is claimed until the actual Loom exists.

The app remains a fictional demo on free services. No new paid resource or billing activation was added. The final recording must hide keys, cookies and verification-code entry; the script describes safe pauses.
