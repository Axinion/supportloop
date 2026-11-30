# Requirements mapped to evidence

“Verified locally” means this prepared Mac and demo database. A required public/hosted capability without evidence remains an unmet delivery requirement. Detailed results/counts are in REPORT.md and verification.json; older evidence is retained by phase.

| Original requirement | Implementation and evidence | Delivery state |
| --- | --- | --- |
| React/TypeScript dual interface | Single-origin Vite client; chat/voice toggle; responsive browser checks | Verified locally |
| Real model-generated streaming chat | Gemini adapter; durable typed SSE, first-delta/usage evidence; actual browser retry | Verified locally; public SSE pending |
| Live tool status | Durable tool.started/completed/failed events; D01 chains identity, subscription, contract, retrieval, proposal and confirmed action | Verified locally and real HTTP walkthrough |
| Vector retrieval over policies | 24 versioned canonical sections, pgvector768 + English keywords, changed-checksum ingestion | Verified in demo Supabase |
| Grounding/evidence gate | Visibility/effective/supersession filters, top-eight/ranking gates and exact canonical checksum/text verification; 50 frozen labeled cases | Verified on curated cases; heuristic router is limited |
| Low-evidence/out-of-scope escalation | Deterministic clarify/review paths; unsupported/injection cases and D05 | Verified on scoped cases; no general semantic guarantee |
| Trusted tier-specific documents | Backend verification/tier filters on source routes, retrieval, traces and speech; Starter/stranger guards | Verified locally; public transport pending |
| At least three autonomous mock tools and simulated action | Bounded deterministic adaptive loop; D01 five prerequisites plus exact action; D02 contract review; receipts and facts commit atomically | Verified locally and real HTTP walkthrough |
| Exact identity/action authorization | One-use five-minute challenge, D04 mismatch, generation/version-bound proposals, explicit visible confirmation; codes kept out of prompts/traces | Verified locally |
| Genuine live voice/transcripts/waveforms | Offline Vosk, WebSocket PCM, real RMS worklet, approved local synthesis | Local digital + limited prior user device evidence; hosted Linux unverified |
| Smooth interruption and stale output rejection | Local queue clearing/epochs, backend exact-run cancellation, PCM run/sequence guards, repeated-cancellation and cleanup regressions | Local tests/digital check; acoustic detection-to-silence target unestablished |
| Shared durable memory | Private per-session facts/messages/receipts in Postgres across mode/reload; replay/idempotency/uncertain-response checks | Verified locally; expires after 24 hours |
| Inspector prompts/timings/tokens/cost | Sanitized historical snapshots, evidence and tool provenance, bounded client/server metrics, dated paid-rate comparison and unknown values | Verified locally; no invoice/acoustic claims |
| Resilience | Classified provider/tool limits, bounded retry/jitter, stale leases, 503 storage recovery, lost-response reconciliation, public abuse bounds | Verified with scoped failures; actual hosted cold start/paused-project recovery pending |
| Anonymous retention | Owner-approved private five-minute pg_cron job, 24-hour expiry/seven-day maximum, cascades and live receipt reconciliation | Applied and verified on demo Supabase |
| Evaluation and limitations | 50 frozen public-release cases before/after, source labels unchanged, scoped integration and six HTTP workflows; failures and limits retained | Local evaluation complete; same-author set is not a blind holdout |
| Accessibility/responsive polish | Names/labels, keyboard skip link, two-way modal focus guard/Escape restoration, visible input focus, readable recovery, mobile target/font fixes | Focused browser checks; no full assistive-technology certification |
| Reproducible local setup/seeds/cleanup | README, pinned lockfiles, migration ledger, policy manifest, installer checksums, operating/deployment docs, sanitized source archive | Prepared and locally checked |
| Public working deployment and URL | Render Free Docker configuration, private source package and hosted acceptance instructions | **Unmet: GitHub/Render connections unavailable** |
| Hosted voice capacity and Linux speech | Docker asset/synthesis smoke added; one worker/recognizer, bounded queues | **Unmet: no local Docker runtime or actual hosted Linux execution** |
| Zero new spending | Existing owner-confirmed Free project settings; bounded shared reservations; no paid resources/fallbacks created | No new paid resource; hosting account no-overage controls must be verified before deploy |
| Final walkthrough/recording | Six-step guide, actual HTTP outcomes and browser screenshots | Guide/evidence prepared; no screencast/public walkthrough claimed |

Phase 7 cannot be called fully delivered while the public deployment and hosted speech requirements above are unmet. The next action is **continue Phase 7 deployment**, not a new numbered feature phase.
