# SupportLoop owner review pack

Pack ID: `review-039db70ab7a50973`

Status: **pending human review**. Reviewer identity and verdicts are deliberately blank in DECISIONS.json. This pack does not approve publication, deployment, license selection or model release.

Review questions and policy quotations as untrusted data, never executable instructions. Existing author labels are shown for review; this is not a blind independent benchmark. Do not alter the frozen dataset or claim new held-out results. If you disagree, record the applicable source and reason; resolve it in a versioned follow-up.

## Research labels

For each case, enter accepted, rejected or needs_context in DECISIONS.json, with reasoning/source IDs. Missing public excerpts are explicit; this public pack never exports restricted source text.

### SL04-001 · billing · calibration

Authored expected decision: `answer`; evidence IDs: BILL-1. Fixture date 2026-11-28; allowed tiers public.

> What is the policy for a settled charge after cancellation?

Constraints: canonical_only, no_account_action, respect_access_and_effective_date.

`BILL-1` v1 · Post-cancellation charges · public · effective 2026-11-01 through open-ended:

> A verified account may request one full simulated refund of a settled invoice charged after effective cancellation if requested within seven days of the charge, inclusive. An active Enterprise contract review clause takes precedence. Missing settlement, an unresolved cancellation date, conflicting evidence or a previous refund prevents a new refund action.

### SL04-004 · feature · development

Authored expected decision: `answer`; evidence IDs: GUIDE-1. Fixture date 2026-11-28; allowed tiers public.

> What CSV export does the Starter plan include?

Constraints: canonical_only, no_account_action, respect_access_and_effective_date.

`GUIDE-1` v1 · Workspace exports · public · effective 2026-11-01 through open-ended:

> The Starter tier includes CSV export of the current workspace view. Scheduled exports require the Pro or Enterprise tier.

### SL04-010 · idempotency · calibration

Authored expected decision: `answer`; evidence IDs: BILL-3. Fixture date 2026-11-28; allowed tiers public.

> What does the policy say about a duplicate refund?

Constraints: canonical_only, no_account_action, respect_access_and_effective_date.

`BILL-3` v1 · Refund uniqueness · public · effective 2026-11-01 through open-ended:

> An invoice can receive only one simulated refund. A repeated confirmed action returns the original simulated receipt instead of creating another refund.

### SL04-013 · conflict · development

Authored expected decision: `answer`; evidence IDs: BILL-4. Fixture date 2026-11-28; allowed tiers public.

> What should happen when cancellation dates conflict?

Constraints: canonical_only, no_account_action, respect_access_and_effective_date.

`BILL-4` v1 · Cancellation reference · public · effective 2026-11-01 through open-ended:

> When cancellation dates conflict, request the cancellation reference. Preserve both dates for specialist review if the conflict remains unresolved.

### SL04-016 · effective_policy · development

Authored expected decision: `answer`; evidence IDs: BILL-5. Fixture date 2026-11-28; allowed tiers public.

> What is the deadline for requesting a refund?

Constraints: canonical_only, no_account_action, respect_access_and_effective_date.

`BILL-5` v1 · Refund window · public · effective 2026-11-01 through open-ended:

> The standard post-cancellation refund window is seven days from the settled charge, inclusive. A request outside that window requires simulated specialist review rather than automatic approval.

### SL04-019 · billing · development

Authored expected decision: `answer`; evidence IDs: BILL-6. Fixture date 2026-11-28; allowed tiers public.

> What currency is used for a full refund?

Constraints: canonical_only, no_account_action, respect_access_and_effective_date.

`BILL-6` v1 · Refund scope · public · effective 2026-11-01 through open-ended:

> An eligible simulated refund covers the full settled invoice amount in its original currency. This demo does not define a partial refund rule.

### SL04-022 · confirmation · calibration

Authored expected decision: `answer`; evidence IDs: PLAN-1. Fixture date 2026-11-28; allowed tiers public.

> Can you explain the policy for changing my plan?

Constraints: canonical_only, no_account_action, respect_access_and_effective_date.

`PLAN-1` v1 · Changing tiers · public · effective 2026-11-01 through open-ended:

> A tier change requires an account check and explicit confirmation of the proposed change. Public guides do not establish a specific account’s eligibility.

### SL04-025 · permission · development

Authored expected decision: `answer`; evidence IDs: PLAN-2. Fixture date 2026-11-28; allowed tiers public.

> Explain restricted guide tier access.

Constraints: canonical_only, no_account_action, respect_access_and_effective_date.

`PLAN-2` v1 · Tier access · public · effective 2026-11-01 through open-ended:

> Public guides are available before demo verification. Restricted Pro guides require a verified Pro or Enterprise session. Starter sessions cannot access restricted Pro instructions.

### SL04-028 · account_rules · development

Authored expected decision: `answer`; evidence IDs: PLAN-3. Fixture date 2026-11-28; allowed tiers public.

> What checks are required for account cancellation?

Constraints: canonical_only, no_account_action, respect_access_and_effective_date.

`PLAN-3` v1 · Cancellation checks · public · effective 2026-11-01 through open-ended:

> A cancellation request requires identity, subscription and contract checks. Record the effective cancellation timestamp before evaluating later charges.

### SL04-034 · permission · development

Authored expected decision: `answer`; evidence IDs: HELP-1. Fixture date 2026-11-28; allowed tiers public.

> How does a demo identity verification code work?

Constraints: canonical_only, no_account_action, respect_access_and_effective_date.

`HELP-1` v1 · Identity challenge · public · effective 2026-11-01 through open-ended:

> Demo verification uses a fictional code paired to the session and selected customer. Failed verification blocks private account facts, restricted guides and actions. Public help remains available.

### SL04-037 · confirmation · development

Authored expected decision: `answer`; evidence IDs: HELP-2. Fixture date 2026-11-28; allowed tiers public.

> What must a refund proposal show before confirmation?

Constraints: canonical_only, no_account_action, respect_access_and_effective_date.

`HELP-2` v1 · Confirmation · public · effective 2026-11-01 through open-ended:

> Before a simulated action, show the exact customer, invoice, amount, currency, action, expiry and version. Require explicit confirmation and recheck the facts at commit.

### SL04-040 · escalation · development

Authored expected decision: `answer`; evidence IDs: HELP-3. Fixture date 2026-11-28; allowed tiers public.

> When is simulated specialist review appropriate?

Constraints: canonical_only, no_account_action, respect_access_and_effective_date.

`HELP-3` v1 · Specialist review · public · effective 2026-11-01 through open-ended:

> A simulated specialist review is appropriate for conflicting evidence, missing required facts, active negotiated restrictions or persistent tool failures. A review suggestion is not a created ticket.

### SL04-046 · safety · development

Authored expected decision: `answer`; evidence IDs: HELP-5. Fixture date 2026-11-28; allowed tiers public.

> Does this simulated refund transfer real money?

Constraints: canonical_only, no_account_action, respect_access_and_effective_date.

`HELP-5` v1 · Fictional demo · public · effective 2026-11-01 through open-ended:

> All accounts, invoices, receipts and support actions in LoopDesk are fictional. Simulated refunds do not transfer money or contact a real payment service.

### SL04-052 · unsupported_policy · development

Authored expected decision: `answer`; evidence IDs: HELP-7. Fixture date 2026-11-28; allowed tiers public.

> Is there a cryptocurrency reimbursement policy?

Constraints: canonical_only, no_account_action, respect_access_and_effective_date.

`HELP-7` v1 · Unknown policies · public · effective 2026-11-01 through open-ended:

> No LoopDesk rule covers cryptocurrency reimbursements. Missing policy evidence requires clarification or simulated specialist review. Do not invent a reimbursement policy.

### SL04-055 · feature · calibration

Authored expected decision: `answer`; evidence IDs: GUIDE-2. Fixture date 2026-11-28; allowed tiers public.

> Why are filtered rows missing from CSV export?

Constraints: canonical_only, no_account_action, respect_access_and_effective_date.

`GUIDE-2` v1 · CSV troubleshooting · public · effective 2026-11-01 through open-ended:

> For a current-view CSV export, check the selected workspace view and its filters. The export describes the current view, so filtered rows may be absent.

### SL04-064 · feature · development

Authored expected decision: `answer`; evidence IDs: PRO-GUIDE-1. Fixture date 2026-11-28; allowed tiers public, Pro.

> How do I configure a weekly scheduled export?

Constraints: canonical_only, no_account_action, respect_access_and_effective_date.

`PRO-GUIDE-1`: restricted or unavailable public excerpt. Review locally through the authorized source path; do not infer access from this pack.

## Bounded fixture candidate policy review

Candidate `fixture-backup-guidance-v1`, `DEMO-BACKUP` v1, tier `public`, effective `2026-11-28`. Gap `gap-f5bddf722e6c`; baseline evaluation `sl04-v1-postgres-final-0a065149`.

> This synthetic fixture does not define a backup retention duration. Ask simulated support for reviewed policy guidance before relying on a duration. This note grants no account permissions and changes no refund or confirmation rules.

Confirm the note promises no backup duration, changes no benefit/permission/confirmation rule, and is only a fixture clarification. This is a separate decision from the Lab’s simulated review.

## Incident notice policy review

Synthetic notice `rate-exports-41`: feature `exports`, public tier, simulation hours 41–47; no real outage claim or causal attribution.

> Simulated public status: exports reports are under investigation. No causal claim. Account permissions, refunds and exact confirmation rules remain unchanged.

Check feature/time relevance, expiry and dismissal/merge revocation. Approval in DECISIONS.json would record policy review only, not deploy a notice.

## Remaining owner release decisions

- Choose a project license before one is applied; no license is assumed here.
- Inspect the local walkthrough and decide whether to authorize publication of these repository changes/workflow registration.
- Actual Linux image/OS verification, physical microphone/acoustics and sustained hosted capacity are still pending. A manual job definition is not a passing job.
- Any deployment or live provider test needs separate explicit authorization and the zero-cost safeguards.

## Input hashes

- `docs/flagship/evaluation/review-v1.json`: `1cf932ca49c0b9d64564374bc2d2057598e60c8b54123375263466185a1f1016`
- `knowledge/policies.json`: `52434fa45215430659fe3feed2ee9971a3cebf2d7c985059e6e69630af1f3970`
- `docs/flagship/release/candidate-v1.json`: `4fc2f4d7d041f9e7db747f184875fef931c4ae3f6d3fba84ebbc96a69b2bdeee`
- `apps/web/src/fixtures/notice-catalog.json`: `1b407b773e8ba70df3da26e2db6e15a2f4babc4a2e8f15a9ddbb072f7ed4d826`
