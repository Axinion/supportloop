import { useState } from "react";
import JOURNEY from "../fixtures/journey-v1.json";
import RECEIPT from "../fixtures/release-v1.json";
import { readLoop, useFixtureLoop, writeLoop } from "../fixture-loop";
import { Button } from "./ui/button";
export function ReleaseExplorer() {
  const state = useFixtureLoop();
  const ready =
    RECEIPT.canonical_verified &&
    RECEIPT.tampered_citation_rejected &&
    RECEIPT.post_transaction_restored &&
    RECEIPT.prior_snapshot_sha256 === RECEIPT.restored_snapshot_sha256 &&
    Object.values(RECEIPT.checks).every(Boolean);
  const [checked, setChecked] = useState(false);
  const [error, setError] = useState("");
  function stage(next: typeof state.stage) {
    const s = readLoop();
    const allowed =
      (next === "validated" && s.gap === RECEIPT.gap_id) ||
      (next === "approved_demo" && s.stage === "validated" && checked) ||
      (next === "released_demo" && s.stage === "approved_demo") ||
      (next === "rolled_back" && s.stage === "released_demo");
    if (!allowed || !ready) return;
    const ok = writeLoop({
      ...s,
      stage: next,
      evaluation: RECEIPT.evaluation_id,
    });
    setError(
      ok ? "" : "Browser storage unavailable; no fixture change applied.",
    );
    setChecked(false);
  }
  function reset() {
    const ok = writeLoop({
      version: 1,
      gap: null,
      notices: [],
      stage: "draft",
      evaluation: null,
    });
    setError(ok ? "" : "Browser storage unavailable.");
    setChecked(false);
  }
  function exportCase() {
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(JOURNEY, null, 2)], {
        type: "application/json",
      }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "supportloop-proposed-case.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function save() {
    const url = URL.createObjectURL(
      new Blob(
        [
          JSON.stringify(
            {
              provenance:
                "synthetic tab-scoped walkthrough; no operational publication",
              state: readLoop(),
              recorded_local_sql_rehearsal: RECEIPT,
              real_human_review: "pending",
            },
            null,
            2,
          ),
        ],
        { type: "application/json" },
      ),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "supportloop-fixture-release.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return (
    <section className="eval-help" aria-label="Closed-loop fixture release">
      <h3>Closed-loop release · fixture only</h3>
      <p>
        Link a reviewed gap proposal to a bounded candidate, inspect recorded
        local SQL checks, approve in simulation, activate in this tab’s offline
        customer workspace, then roll back. No deployed corpus or live
        conversation changes.
      </p>
      <details>
        <summary>Owned synthetic ticket → recording → proposed case</summary>
        <p>
          Recorded local trace <code>{JOURNEY.trace_id}</code> → ticket{" "}
          <code>{JOURNEY.ticket_id}</code>, reason {JOURNEY.reason}. Controlled
          embedding, zero provider calls/actions; IDs are fictional local test
          data.
        </p>
        <p>
          New case <code>{JOURNEY.new_case.id}</code>: {JOURNEY.new_case.query}.
          Expected {JOURNEY.new_case.expected_decision}; human review pending.{" "}
          {JOURNEY.link_scope}. This case is not added to the frozen benchmark.
        </p>
        <Button variant="outline" onClick={exportCase}>
          Export proposed regression case
        </Button>
      </details>
      <ol>
        <li>
          Sanitized synthetic unresolved summaries → gap{" "}
          <code>{RECEIPT.gap_id}</code>: {RECEIPT.summary_ids.join(", ")}
        </li>
        <li>
          Baseline evaluation <code>{RECEIPT.baseline_evaluation_id}</code> →
          candidate <code>{RECEIPT.candidate_id}</code>
        </li>
        <li>
          Candidate-specific schema/canonical/rollback gate{" "}
          <code>{RECEIPT.evaluation_id}</code>. This is a smoke gate, not
          independent model-quality evaluation.
        </li>
      </ol>
      <p>
        Recorded SQL rehearsal: {RECEIPT.baseline_chunks} →{" "}
        {RECEIPT.released_chunks} → {RECEIPT.restored_chunks} chunks; original
        snapshot restored. Vectors are synthetic. Runtime heuristics and the
        Phase 05 disabled candidate remain unchanged.
      </p>
      <blockquote>{RECEIPT.document.text}</blockquote>
      <p>
        Selected gap:{" "}
        {state.gap ?? "none — use the gap queue’s release handoff"}. Stage:{" "}
        <strong aria-label="Fixture release stage">{state.stage}</strong>.
        Approved incident notices in this tab: {state.notices.length}.
      </p>
      <div className="ticket-actions">
        <Button
          variant="outline"
          disabled={
            !ready ||
            state.gap !== RECEIPT.gap_id ||
            !["draft", "rolled_back"].includes(state.stage)
          }
          onClick={() => stage("validated")}
        >
          Validate bounded fixture candidate
        </Button>
        <label>
          <input
            type="checkbox"
            checked={checked}
            onChange={(e) => setChecked(e.target.checked)}
          />{" "}
          I reviewed the public fixture text, date, evidence and smoke-gate
          limits. Simulated approval only.
        </label>
        <Button
          variant="outline"
          disabled={state.stage !== "validated" || !checked}
          onClick={() => stage("approved_demo")}
        >
          Approve fixture release in simulation
        </Button>
        <Button
          variant="outline"
          disabled={state.stage !== "approved_demo"}
          onClick={() => stage("released_demo")}
        >
          Activate offline fixture candidate
        </Button>
        <Button
          variant="outline"
          disabled={state.stage !== "released_demo"}
          onClick={() => stage("rolled_back")}
        >
          Roll back offline fixture candidate
        </Button>
        <Button variant="outline" onClick={reset}>
          Reset closed-loop demo
        </Button>
        <Button variant="outline" onClick={save}>
          Export closed-loop provenance
        </Button>
      </div>
      <a href="/?mode=fixture">Open offline customer and agent context</a>
      <p role="status">
        {error ||
          "State is tab-scoped synthetic storage; reset clears candidate and notice approvals. No private data is stored."}
      </p>
    </section>
  );
}
