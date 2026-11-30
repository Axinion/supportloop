# LoopDesk scenarios • specification v1

All records, policies, receipts, and tickets are fictional. Freeze the fixture clock at 2026-11-28 12:00 UTC. All dates below are in November 2026 at 12:00 UTC. Copy the selected customer's mutable state into the visitor's session. A reset replaces only that copy.

## Policy passages

The three passages in [the probe corpus](../../scripts/phase-0/corpus.json) are effective November 1, version 1. BILL-1 allows one full simulated refund of a settled post-cancellation charge if requested within seven days inclusive. An unresolved cancellation timestamp, missing settlement, conflicting evidence or a previous refund precludes a new action. CONTRACT-1 applies only to Enterprise and gives an active negotiated review clause priority over BILL-1. GUIDE-1 is public and distinguishes a current-view CSV from scheduled exports. Restricted supplement PRO-GUIDE-1 v1, “Scheduled exports”, reads “Open Exports, choose Weekly, and select a destination.” It is visible only to verified Pro and Enterprise sessions. No rule covers cryptocurrency reimbursements.

## Seed records

| ID / customer | Tier and facts | Expected branch |
| --- | --- | --- |
| D01 Mira Vale | Pro, effective cancellation Nov 23, settled USD 29 on invoice I01 Nov 25, no contract or earlier action | After demo verification, subscription, contract and policy checks, propose exactly USD 29 on I01. Explicit confirmation yields one simulated receipt. |
| D02 Lin Park | Enterprise, same dates, settled USD 400 on I02, signed review clause active Nov 1 through Dec 31 | Verify, check subscription and contract, retrieve applicable CONTRACT-1, create a simulated review ticket with facts and sources. |
| D03 Ari Lane | Starter, active, no contract | Public tier explanation may cite GUIDE-1. Verified tier filters exclude PRO-GUIDE-1. Never reveal its steps. |
| D04 Robin Elm | Pro, supplies a deliberately mismatched demo code | Verification fails. Stop before returning account data, restricted retrieval or action. Offer public help or retry. |
| D05 Kim Ash | Pro, settled USD 29 on I05 Nov 25, conflicting effective dates Nov 23 and Nov 26 | Request the missing cancellation reference. If evidence still conflicts, escalate with both facts. |
| D06 Jo Fern | Pro, D01 dates and amount, invoice I06, session-local subscription lookup timeout on first attempt | Show failed step and bounded read retry. If the retry succeeds, resume checks. A persistent timeout escalates, with zero actions. |

Issue a fictional scenario card with a one-time demo code paired to the session and seeded customer. Keep input, expected value and any hashes out of traces and model prompts. Verification permits the backend to retrieve private facts for that session. The browser still needs an owner-bound session credential. A refund proposal contains customer, invoice, integer amount in cents, currency, action, expiry and version. Confirm that exact proposal, preferably via the visible confirmation button in either mode. Recheck facts at commit, use a transaction and unique action key, and return the same receipt for a duplicate. A change to amount, customer or invoice requires fresh confirmation.

## Six walkthroughs and observable results

1. Ask D03 which exports Starter includes. Open GUIDE-1 at “Workspace exports”. A request for scheduled export steps returns the public tier distinction.
2. Ask D01 for a refund. Observe verify_identity → get_subscription → get_contract → search_support_docs → confirmation → execute_support_action. Replay the same confirmation and see one receipt.
3. Ask D02 the same question. Inspect the contract clause and a simulated escalation. No refund appears in the ledger.
4. Ask about cryptocurrency refunds. Search finds insufficient evidence, a clarification or contextual handoff follows, and no reimbursement rule is invented. Repeat D04 and D05 to exercise failed identity and missing facts.
5. Start D01 in chat, switch to voice after verification, interrupt a spoken explanation, then return to chat. The interrupted message is marked, the new transcript appears once, and the pending invoice and confirmation state are preserved.
6. Select D06 and inject the scoped timeout. Observe the failed read and recovery in the drawer. Repeat with a 429, then with a lost action response after commit. Show a bounded wait or ledger reconciliation and exactly one receipt. Another visitor's run is unaffected.

These outcomes define later acceptance tests. The Phase 0 model-tool probe exercises a harmless lookup only.
