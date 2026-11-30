# Phase 3 grounding engine · November 29, 2026

Implemented locally using the existing Gemini Free project and Supabase. Public deployment still needs a source repository and Render workspace access.

## Delivered

- `knowledge/policies.json` contains 24 authored fictional policy/guide sections, with IDs, titles, topics, versions, effective intervals, precedence, visibility, keywords and exact display text. It preserves the six scenario rules. Twenty sections are public and four require later verified access.
- `scripts/phase-3/ingest.py` validates the complete manifest before requests. It embeds only changed checksums using gemini-embedding-001, RETRIEVAL_DOCUMENT and 768 dimensions. An atomic publication replaces obsolete sections. Repeating the initial ingestion published 24 sections with zero additional embeddings.
- A private pgvector table stores canonical passages and fixed embedding metadata. Queries use RETRIEVAL_QUERY, English full-text ranking and cosine ranking, fused by reciprocal rank with k=60. Access and effective-version filters precede candidate ranking. Exact vector scans suit this small corpus; an approximate index is unnecessary at this size.
- The policy route replaces the Phase 2 hold with retrieved public evidence, clarification or a review suggestion. The current topic controls routing. Explicit contextual follow-ups can reuse the previous policy question, while a new general question resumes model streaming.
- Policy delivery is deliberately extractive. It selects a covered intent from the top eight retrieved candidates and releases the exact canonical passage with a citation. It does not generate a policy draft through Gemini. This avoids requiring a model to judge its own unsupported prose. General chat continues using the existing incremental text provider.
- Before releasing any policy answer, the service checks exact source text, checksum, title, version, effective date and public access again under the run/session lock. A shared corpus lock prevents ingestion from changing evidence during that release transaction. Changed or conflicting evidence withholds policy claims. The answer event and final message retain the same source IDs and citation snapshot.
- Saved citation buttons open the exact currently authorized version, title, section, effective date and excerpt from Postgres. Restricted and expired sources return 404. Source reads no longer use the Phase 0 sample JSON. Saved citation buttons survive reload.
- Embedding dispatches have a durable allowance of 100 batch calls per Pacific day, separate from the existing text-model allowance. There are no automatic embedding retries or paid fallback. Errors use the existing saved-question recovery states.

## Verification

| Check | Evidence |
| --- | --- |
| Ingestion | Initial live batch embedded 24 changed sections. The immediate repeat embedded zero. The refactored atomic publisher has a rollback-based update/removal regression. |
| Retrieval development set | First run passed 15/16. A confirmation question selected the refund rule because of intent priority. After correcting priority, all 16 passed. `evaluation.json` records expected citations, actual citations, decision and top retrieved IDs. |
| Grounding guards | Five focused cases cover malformed/duplicate metadata, date/access/version changes, tampered citations, conflicting evidence, injection requests, restricted candidate exclusion and atomic update/removal of obsolete chunks. All passed. |
| Existing behavior | The combined session/run/provider/grounding run passed 27 cases before the final publication test was added. The five-case grounding suite and targeted final policy-routing/release regression passed afterward, for 28 distinct cases. The latter verifies no answer delta precedes verification, contextual policy follow-up and return to general streaming. |
| Browser | A real query embedding produced the cited Starter CSV rule. Its source button opened GUIDE-1 v1, Workspace exports, with the exact canonical text and effective date. Reload preserved the saved answer and citation. |
| Build | Pydantic/OpenAPI and TypeScript generation, production frontend build, Ruff and formatting checks passed. Seventeen generated/documentation/corpus files were scanned for configured credential values, with none found. |
| Database security | Advisor returned nine INFO notices for private RLS tables without public policies and no warnings/errors. A direct privilege query confirmed both anon and authenticated cannot SELECT the knowledge table. Schema/table privileges remain revoked from browser roles. |

The routing/evidence gate currently accepts the intended passage only within the top eight fused candidates, with cosine similarity at least 0.35 or a positive lexical score. These are conservative development heuristics evaluated on the small curated set. The confirmation priority was adjusted using that set. There is no independent holdout, calibrated confidence probability or general accuracy claim. Broader paraphrase and adversarial evaluation belongs in the final evaluation phase.

## Scope and limitations

The policy clock remains the scenario specification's fixed 2026-11-28 date, rather than the computer's current date. Effective intervals are start-inclusive and end-exclusive. Newer effective versions supersede older versions; equal-precedence conflicting sections require review. The public precedence guide describes the negotiated Enterprise override without exposing the restricted contract passage.

All runtime retrieval is public-only in this phase. Browser-selected tiers and claims such as “I am verified” cannot unlock restricted sources. Trusted identity and account tools arrive in Phase 4. No refund eligibility determination, account lookup, receipt, ticket or real action is performed. A specialist-review suggestion does not create a ticket.

The answer verifier checks exact excerpts and access mechanically. It does not claim open-ended semantic entailment, evaluate generated prose, or prove the authored fictional rules are appropriate outside this demo. The explicit intent router is narrow and can clarify valid paraphrases it does not recognize. It currently selects one policy section per answer. Combining several rules into an individualized decision remains tool-phase work.

Policy answers have no text-model token usage or text-generation first-token time. Their release and total timing still come from durable run records; browser first display remains measured by the client. Query embeddings are actual provider requests, and embedding token usage/invoice costs are unavailable in the current trace. The diagnostics label this distinction. Stored conversation prompts on grounded runs are context records, not evidence that a text-model dispatch occurred.

Citation snapshots remain saved with completed messages. The viewer rechecks current visibility and effective version, so a superseded source can become unavailable rather than opening a different version. Retention cleanup, hosted performance, Docker, physical voice and broader public abuse controls remain open from earlier phases.

No account upgrade, payment method or billing activation was needed. No new manual Gemini/Supabase setup is required. Public deployment remains pending the previously identified source repository and authorized Render access.

## References and continuation

Implementation references checked November 29 include [Supabase hybrid search](https://supabase.com/docs/guides/ai/hybrid-search), [Gemini embeddings](https://ai.google.dev/gemini-api/docs/embeddings), and the [Supabase changelog](https://supabase.com/changelog). Relevant recent CLI changes did not require changing the existing project. [Advisor explanation](https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy).

[Phase 4 continuation](PHASE_4_PROMPT.md). Begin it only when requested.
