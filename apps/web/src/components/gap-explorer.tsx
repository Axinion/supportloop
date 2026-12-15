import { readLoop, selectGap, writeLoop } from "../fixture-loop";
import RECEIPT from "../fixtures/release-v1.json";
import { useState } from "react";
import RAW from "../fixtures/gaps-v1.json?raw";
import PUBLIC from "../fixtures/public-demo.json";
import { Button } from "./ui/button";
import { Modal } from "./modal";
import { SourceDrawer } from "./source-drawer";
import type { Source } from "../api";
type Cluster = {
  id: string;
  members: string[];
  queries: string[];
  count: number;
  rank: number;
  reason: string;
  window: string;
  singleton: boolean;
  nearest_sources: { id: string; version: number; similarity: number }[];
};
const report = JSON.parse(RAW) as {
  candidate: {
    clusters: Cluster[];
    metrics: {
      gap_precision: number;
      gap_recall: number;
      pairwise_precision: number;
      pairwise_recall: number;
      singleton_rate: number;
      false_positive_ids: string[];
    };
  };
  embedding_comparison: string;
  review_status: string;
};
export function GapExplorer({ evaluationId }: { evaluationId: string }) {
  const [clusters, setClusters] = useState(report.candidate.clusters);
  const [selected, setSelected] = useState(clusters[0]?.id ?? "");
  const [states, setStates] = useState<Record<string, string>>({});
  const [history, setHistory] = useState<string[]>([]);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const draft =
    drafts[selected] ??
    "Draft outline only: describe the unresolved question and request approved policy facts. Do not invent a rule.";
  function setDraft(value: string) {
    revokeRelease();
    setDrafts((d) => ({ ...d, [selected]: value }));
  }
  const [target, setTarget] = useState("");
  const [reviewed, setReviewed] = useState(false);
  const [source, setSource] = useState<Source | null>(null);
  const [detail, setDetail] = useState(false);
  const cluster = clusters.find((c) => c.id === selected);
  const locked = history.length >= 40;
  const [handoffStatus, setHandoffStatus] = useState("");
  function revokeRelease() {
    const s = readLoop();
    if (s.gap === selected || s.gap === target)
      writeLoop({ ...s, gap: null, stage: "draft", evaluation: null });
  }
  function record(status: string) {
    if (!cluster || locked) return;
    if (status !== "reviewed_demo") revokeRelease();
    setStates((s) => ({ ...s, [cluster.id]: status }));
    setHistory((h) => [
      ...h,
      `${cluster.id}: ${status} (local simulated review)`,
    ]);
  }
  function merge() {
    if (!cluster || !target || target === cluster.id || locked) return;
    const to = clusters.find((c) => c.id === target);
    if (!to) return;
    revokeRelease();
    const members = [...new Set([...to.members, ...cluster.members])];
    setClusters((cs) =>
      cs
        .filter((c) => c.id !== cluster.id)
        .map((c) =>
          c.id === target
            ? {
                ...c,
                members,
                count: members.length,
                queries: [...new Set([...c.queries, ...cluster.queries])],
              }
            : c,
        ),
    );
    setHistory((h) => [
      ...h,
      `${cluster.id} merged into ${target} (local simulation)`,
    ]);
    setStates((s) => ({ ...s, [target]: "open" }));
    setReviewed(false);
    setSelected(target);
    setTarget("");
  }
  function exportReport() {
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(report, null, 2)], { type: "application/json" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "supportloop-gap-comparison.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function save() {
    if (!cluster) return;
    const proposal = {
      schema_version: 1,
      provenance:
        "synthetic fixture proposal; local simulated review, not publication",
      cluster_id: cluster.id,
      status: states[cluster.id] ?? "open",
      baseline_evaluation_id: evaluationId,
      candidate_evaluation_id: null,
      evaluation_gate: "pending candidate-specific regression",
      approved_for_publication: false,
      fixture_change: {
        id: `GAP-${cluster.id.slice(4).toUpperCase()}`,
        version: 1,
        title: "Proposed documentation — review required",
        section: "Unresolved support topic",
        topic: "support",
        tier: "public",
        effective_from: "2026-11-28",
        effective_to: null,
        precedence: 10,
        keywords: "proposed documentation",
        text: draft,
      },
      history,
    };
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(proposal, null, 2)], {
        type: "application/json",
      }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "supportloop-knowledge-candidate.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return (
    <section className="eval-help" aria-label="Knowledge gap intelligence">
      <h3>Knowledge gap intelligence · synthetic review queue</h3>
      <p>
        Missing evidence is a candidate signal, not proof of a documentation
        gap. Permission denial, provider outages, retrieval failures,
        unsupported intent and contradictory/outdated evidence are separate
        reasons. No operational/private data is read.
      </p>
      <p>
        {report.embedding_comparison} Agent-authored benchmark labels await
        human review.
      </p>
      <p>
        Candidate gap precision{" "}
        {report.candidate.metrics.gap_precision.toFixed(3)}, recall{" "}
        {report.candidate.metrics.gap_recall.toFixed(3)}; pair precision{" "}
        {report.candidate.metrics.pairwise_precision.toFixed(3)}, recall{" "}
        {report.candidate.metrics.pairwise_recall.toFixed(3)}. Inspect the
        exported report for denominators and limitations.
      </p>
      <Button variant="outline" onClick={exportReport}>
        Export gap comparison
      </Button>
      <label>
        Gap queue
        <select
          aria-label="Gap cluster"
          value={selected}
          onChange={(e) => {
            setSelected(e.target.value);
            setReviewed(false);
            setTarget("");
          }}
        >
          {clusters.map((c) => (
            <option key={c.id} value={c.id}>
              {c.id} · {c.count} unique summaries · {states[c.id] ?? "open"}
            </option>
          ))}
        </select>
      </label>
      {cluster && (
        <>
          <p>
            {cluster.window} · reason {cluster.reason} · offline priority{" "}
            {cluster.rank.toFixed(2)} ·{" "}
            {cluster.singleton
              ? "Singleton: weak recurrence evidence"
              : "Recurring candidate"}
          </p>
          <p>
            Priority sums severity × evidence quality × 0.8^age in the synthetic
            window. Scores and source suggestions remain from the original
            offline analysis after local merges.
          </p>
          <Button variant="outline" onClick={() => setDetail(true)}>
            Inspect gap and sources
          </Button>
          <div className="ticket-actions">
            <Button
              variant="outline"
              disabled={locked}
              onClick={() => record("dismissed")}
            >
              Dismiss candidate
            </Button>
            <Button
              variant="outline"
              disabled={locked}
              onClick={() => record("addressed")}
            >
              Mark addressed
            </Button>
            <Button
              variant="outline"
              disabled={locked}
              onClick={() => record("draft")}
            >
              Draft article
            </Button>
          </div>
          <label>
            Merge into
            <select
              aria-label="Merge target"
              value={target}
              onChange={(e) => setTarget(e.target.value)}
            >
              <option value="">Choose another candidate</option>
              {clusters
                .filter((c) => c.id !== selected)
                .map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.id}
                  </option>
                ))}
            </select>
          </label>
          <Button
            variant="outline"
            disabled={locked || !target}
            onClick={merge}
          >
            Merge candidates locally
          </Button>
          {["draft", "reviewed_demo"].includes(states[selected]) && (
            <div className="ticket-form">
              <p>
                Proposed fixture: GAP-{cluster.id.slice(4).toUpperCase()} ·
                version 1 · public tier · effective November 28, 2026 (fixture
                clock). Candidate-specific evaluation is pending.
              </p>
              <label htmlFor="knowledge-draft">
                Synthetic article proposal
              </label>
              <textarea
                id="knowledge-draft"
                maxLength={1600}
                rows={5}
                value={draft}
                onChange={(e) => {
                  setDraft(e.target.value);
                  setReviewed(false);
                  setStates((s) => ({ ...s, [selected]: "draft" }));
                }}
              />
              <label>
                <input
                  type="checkbox"
                  checked={reviewed}
                  onChange={(e) => setReviewed(e.target.checked)}
                />{" "}
                I checked this synthetic proposal's policy scope, version,
                effective date and access tier. Candidate-specific evaluation is
                still pending.
              </label>
              <Button
                variant="outline"
                disabled={!reviewed || locked || draft.trim().length < 10}
                onClick={() => record("reviewed_demo")}
              >
                Record simulated draft review
              </Button>
            </div>
          )}
          <p role="status">
            Review state: {states[selected] ?? "open"}. Changes are in-memory on
            this page; export to retain them. No article is published or
            ingested.
          </p>
          <p>
            The bounded release candidate is a separate fixed clarification
            note, not automatic publication of edited draft text. Only the
            backup clarification gap has a release candidate.
          </p>
          <Button
            variant="outline"
            disabled={
              states[selected] !== "reviewed_demo" ||
              selected !== RECEIPT.gap_id ||
              [...cluster.members].sort().join() !==
                [...RECEIPT.summary_ids].sort().join() ||
              locked
            }
            onClick={() =>
              setHandoffStatus(
                selectGap(selected)
                  ? "Gap evidence linked to bounded release below."
                  : "Browser storage unavailable; handoff not saved.",
              )
            }
          >
            Link gap evidence to fixture release
          </Button>
          <p role="status">{handoffStatus}</p>
          <Button variant="outline" onClick={save}>
            Export knowledge proposal
          </Button>
          <ol>
            {history.map((h, i) => (
              <li key={i}>{h}</li>
            ))}
          </ol>
        </>
      )}
      {detail && cluster && (
        <Modal
          title="Gap evidence and source comparison"
          wide
          onClose={() => setDetail(false)}
        >
          <div className="eval-help">
            <p>
              Unique support: {cluster.count}; representatives are sanitized
              synthetic summaries.
            </p>
            <ul>
              {cluster.queries.map((q) => (
                <li key={q}>{q}</li>
              ))}
            </ul>
            <h4>Closest existing public sources</h4>
            {cluster.nearest_sources.map((s) => (
              <Button
                key={s.id}
                variant="outline"
                onClick={() => {
                  const p = PUBLIC.sources.find(
                    (p) => p.id === s.id && p.version === s.version,
                  );
                  if (p) setSource(p);
                }}
              >
                {s.id} v{s.version} · lexical cosine {s.similarity.toFixed(3)}
              </Button>
            ))}
            <p>
              A near source may indicate retrieval failure instead of missing
              documentation. A singleton is retained as noise/review material,
              not counted as strong recurrence. Review before drafting. Human
              review and candidate regression are required before any future
              publication.
            </p>
          </div>
        </Modal>
      )}
      {source && (
        <SourceDrawer source={source} onClose={() => setSource(null)} />
      )}
    </section>
  );
}
