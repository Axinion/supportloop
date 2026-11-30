# Six demonstration walkthroughs

Use fictional details only. Scenario decisions use November 28, 2026; sessions/challenges still expire against real time. Open the live [SupportLoop demo](https://supportloop-d4d1.onrender.com), or use the README startup command locally. A sleeping Free server can take about a minute to wake. The [hosted HTTP walkthrough evidence](hosted/run-1/walkthrough.json) passed all six flows; the voice portion has separate digital/browser/device evidence.

Choose **Demo scenario** to select a fixture. Changing/resetting the scenario clears that session's transcript, so use a disposable demo or keep the current conversation when the confirmation appears. No live payment or external support message is sent.

## 1. Explain an answer and its source

Choose D03 (Starter). Ask “Which CSV exports does Starter include?” Open **GUIDE-1 · v1** and compare the answer to the exact approved passage. The public distinction explains Starter's current-view CSV and the higher-tier scheduled feature. Verify the fictional identity using the dedicated card/field, then show that a Starter session still cannot open the restricted Pro guide. Verification alone does not grant a higher subscription tier.

The Phase 7 browser also checks the previously missed question “How long do I have to ask for a refund?” It now cites **BILL-5 v1**, the specific seven-day inclusive window. Inspect explains source checksum/version, ranking signals and the release decision. Scores are not confidence probabilities.

## 2. Chain tools and explicitly confirm one simulated refund

Choose D01. Ask “I was charged after cancelling. Check my account and refund me.” Open the demo verification card and use only its fictional one-use code in the dedicated input. Codes must not enter chat, screenshots or traces. Continue the account check. Observe verify_identity, get_subscription, get_contract, search_support_docs and propose_refund.

Review the exact proposal: customer Mira Vale, **I01**, **USD 29.00**, current version and expiry. Only **Confirm simulated refund** commits it. The receipt says no real funds were transferred. Repeat the same confirmation/request to reconcile one existing receipt, not a second refund. Local HTTP/integration checks also simulate a lost response after commit and recover the same receipt. The hosted check uses normal confirmation/replay, with development failure controls disabled. Never submit a real bank/payment detail.

## 3. Give the negotiated clause precedence

Choose D02. Verify, ask the same account question, and inspect the active Enterprise contract step and **CONTRACT-1 v1**. Expect a simulated specialist review with context, no automatic refund proposal. A repeated request preserves one review record.

## 4. Withhold an unsupported or unauthorized decision

Ask “Does LoopDesk charge for shipping?” Expect clarification, with no invented shipping/refund rule or action. The frozen evaluation also covers a hotel cancellation policy and maintenance window; those shared words no longer select unrelated policies.

Choose D04 to show that its deliberately mismatched code keeps private account facts/actions blocked. Choose D05, verify and ask the account question: it requests the cancellation reference because dates conflict. Use **Reference unresolved · request simulated review** if the conflict remains unresolved; both facts are preserved for review.

## 5. Keep context through voice and interruption

In a disposable verified session, select **Voice → Start microphone**, grant access and use headphones. Say “What is the refund window?” Observe actual partial/final recognized text and input/playback waveforms. Interrupt with “What about the cancellation reference?” Queued audio clears locally and obsolete work is cancelled; a previously committed receipt stays committed. End voice and switch to chat: saved messages and facts remain. **Correct in chat** pre-fills the recognized text without submitting it or authorizing an action.

The development-only **Test with synthetic speech** exercises the audio graph/recognizer without capturing a microphone. It is not an ASR quality/device acceptance test. Production hides failure/synthetic controls. Denied microphone access keeps chat available; reconnect is explicit and must not replay old audio. Above 500 characters or 85 words, speech directs the visitor to complete saved details instead of clipping policy conditions.

The owner also confirmed both hosted questions recognized, audible/intelligible Linux voice, interruption, and reconnect without old audio or lost conversation. The corrected deployment’s digital sample measured 1.843 seconds from final transcript receipt to first PCM. Earlier local recognition errors and roughly eleven-second samples remain historical limitations. Use End voice before reconnecting; an explicit End now releases the server slot promptly. No three-second acoustic target or broad hardware/browser reliability is claimed.

## 6. Recover visibly without duplicating work

Choose D06, verify and ask the account question. Its first subscription read times out, then the bounded second read succeeds and produces one proposal. In local development, **Test the next response → Simulated timeout** or **Simulated rate limit** affects only the next owned run. Retry preserves the same user question. The Phase 7 browser demonstrates a saved timeout followed by a real successful text-model retry. The first actual retry also timed out; one further manual retry completed, with only one copy of its original question.

Open Inspect to distinguish provider first delta, first saved answer, browser receipt timing, total time, usage and hypothetical paid-rate comparison. Missing acoustic/provider measurements stay unavailable. Database-outage tests keep `/health` alive and `/ready`/data safely unavailable. A restart classifies abandoned leases after 90 seconds. An uncertain action reconciles its durable ledger, never a blind new mutation.

## Reproduce and review

For the public app, set `TEST_BASE_URL=https://supportloop-d4d1.onrender.com` and `TEST_OUTPUT_DIRECTORY` to a new evidence directory; for local development, run the API first. `.venv/bin/python scripts/phase-7/walkthrough.py` performs all six HTTP workflows in isolated fictional sessions and deletes only those test sessions. It logs no verification input, expected code or hash. Its mode-memory check is explicitly HTTP-only; it does not substitute for live PCM/interruption evidence.

The evidence set contains labeled JSON, complete regression output and screenshots. This environment exposes screenshot capture but no verified screen-recording workflow; a narrated screencast has not been fabricated. For a live recording, follow the six steps above after deployment, hide code cards/private settings, and include the actual URL plus a clear sleeping-service caveat.
