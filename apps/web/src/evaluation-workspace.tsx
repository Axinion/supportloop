import { useMemo, useState } from "react";
import {
  ArrowDownToLine,
  ArrowUpRight,
  BookOpen,
  Check,
  ChevronRight,
  FlaskConical,
  Info,
  Search,
  X,
} from "lucide-react";
import RAW_TEXT from "./fixtures/evaluation-v1.json?raw";
import REVIEW from "../../../docs/flagship/evaluation/review-v1.json";
import SHADOW from "./fixtures/uncertainty-shadow.json";
import TIMING from "./fixtures/evaluation-timing.json";
import HISTORY from "./fixtures/evaluation-history.json";
import { ReleaseExplorer } from "./components/release-explorer";
import { IncidentExplorer } from "./components/incident-explorer";
import { GapExplorer } from "./components/gap-explorer";
import { TwinExplorer } from "./components/twin-explorer";
import { AppShell } from "./components/app-shell";
import { Modal } from "./components/modal";
import { Button } from "./components/ui/button";

type Method = "keyword" | "tfidf" | "rrf";
type Split = "all" | "development" | "calibration" | "test";
type Case = {
  id: string;
  family: string;
  split: string;
  category: string;
  query: string;
  tiers: string[];
  on: string;
  expected_sources: string[];
  expected_decision: string;
};
type Result = {
  case_id: string;
  method: Method;
  decision: string;
  runtime_decision: string;
  actual_sources: string[];
  passed: boolean;
  error: string | null;
  recall5: number | null;
  mrr: number | null;
  ndcg5: number | null;
  canonical: boolean;
  ranking: { id: string; version: number; score: number }[];
};
type Summary = {
  n: number;
  families: number;
  relevant_n: number;
  passed: number;
  case_success: number | null;
  recall5: number | null;
  mrr: number | null;
  ndcg5: number | null;
  answer_n: number;
  citation_n: number;
  citation_correctness: number | null;
  abstained_n: number;
  expected_abstention_n: number;
  abstention_precision: number | null;
  abstention_recall: number | null;
  errors: Record<string, number>;
};
type Interval = {
  delta: number;
  lower: number;
  upper: number;
  families: number;
  n: number;
  iterations: number;
  unit: string;
};
type Artifact = {
  id: string;
  provenance: string;
  backend_version: string;
  baseline_commit: string;
  provider_requests: number;
  protocol: {
    dataset_sha256: string;
    corpus_sha256: string;
    core_sha256: string;
    backend: string;
    config: Record<string, unknown>;
  };
  cases: Case[];
  results: Result[];
  summaries: Record<Method, Record<Split, Summary>>;
  comparisons: Record<"tfidf" | "rrf", Record<string, Interval | null>>;
  limitations: string[];
};
const data = JSON.parse(RAW_TEXT) as Artifact;
const configs: Record<Method, { name: string; short: string; detail: string }> =
  {
    keyword: {
      name: "PostgreSQL keyword",
      short: "Keyword",
      detail: "Native English ts_rank_cd · baseline",
    },
    tfidf: {
      name: "TF-IDF cosine",
      short: "TF-IDF",
      detail: "Corpus-only sparse lexical vectors",
    },
    rrf: {
      name: "Hybrid RRF control",
      short: "RRF",
      detail: "Keyword + lexical vectors · k = 60",
    },
  };
const pct = (value: number | null) =>
  value === null ? "—" : `${(value * 100).toFixed(1)}%`;
const decimal = (value: number | null) =>
  value === null ? "—" : value.toFixed(3);
const words = (value: string) => value.replaceAll("_", " ");
function download(value: unknown, name: string, type = "application/json") {
  const text =
    typeof value === "string" ? value : JSON.stringify(value, null, 2) + "\n";
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function csvCell(value: string) {
  const safe = /^[\s]*[=+\-@]/.test(value) ? "'" + value : value;
  return '"' + safe.replaceAll('"', '""') + '"';
}

export function EvaluationWorkspace() {
  const [method, setMethod] = useState<Method>("rrf");
  const [split, setSplit] = useState<Split>("test");
  const [category, setCategory] = useState("all");
  const [outcome, setOutcome] = useState("all");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(0);
  const [selected, setSelected] = useState<Case | null>(null);
  const [panel, setPanel] = useState<
    "definitions" | "protocol" | "history" | "corpus" | null
  >(null);
  const map = useMemo(
    () =>
      new Map(
        data.results
          .filter((r) => r.method === method)
          .map((r) => [r.case_id, r]),
      ),
    [method],
  );
  const baseMap = useMemo(
    () =>
      new Map(
        data.results
          .filter((r) => r.method === "keyword")
          .map((r) => [r.case_id, r]),
      ),
    [],
  );
  const rows = useMemo(
    () =>
      data.cases.filter(
        (c) =>
          (split === "all" || c.split === split) &&
          (category === "all" || c.category === category) &&
          (!query ||
            `${c.id} ${c.query} ${c.family}`
              .toLowerCase()
              .includes(query.toLowerCase())) &&
          (outcome === "all" ||
            (outcome === "passed"
              ? map.get(c.id)?.passed
              : outcome === "failed"
                ? !map.get(c.id)?.passed
                : map.get(c.id)?.error === outcome)),
      ),
    [method, split, category, outcome, query, map],
  );
  const metrics = data.summaries[method][split];
  const baseline = data.summaries.keyword[split];
  const interval =
    method === "keyword" || split === "all"
      ? null
      : data.comparisons[method][split];
  const result = selected ? map.get(selected.id) : null;
  function resetFilters() {
    setCategory("all");
    setOutcome("all");
    setQuery("");
    setPage(0);
  }
  function csv() {
    const lines = [
      [
        "case",
        "family",
        "split",
        "query",
        "method",
        "expected_sources",
        "actual_sources",
        "decision",
        "passed",
        "error",
      ]
        .map(csvCell)
        .join(","),
      ...rows.map((c) => {
        const r = map.get(c.id)!;
        return [
          c.id,
          c.family,
          c.split,
          c.query,
          method,
          c.expected_sources.join(";"),
          r.actual_sources.join(";"),
          r.decision,
          String(r.passed),
          r.error ?? "",
        ]
          .map(csvCell)
          .join(",");
      }),
    ];
    download(
      lines.join("\r\n") + "\r\n",
      `supportloop-${method}-${split}-filtered.csv`,
      "text/csv;charset=utf-8",
    );
  }
  const customer = () => location.assign("/?mode=fixture");
  return (
    <AppShell
      provenance="artifact"
      workspace="evaluation"
      title="Evaluation Lab"
      history={[]}
      onOpen={customer}
      onNew={customer}
      onCustomer={customer}
      onKnowledge={() => setPanel("corpus")}
      onDetails={() => setPanel("protocol")}
      onHelp={() => setPanel("definitions")}
      onInspect={() => setPanel("protocol")}
    >
      <div className="conversation-header">
        <div>
          <div className="eyebrow">EVALUATION LAB</div>
          <h1>Measure before you change.</h1>
          <p>
            Reproducible retrieval controls. Visible failures. Honest limits.
          </p>
        </div>
        <Button
          variant="outline"
          onClick={() => download(data, `${data.id}.json`)}
        >
          <ArrowDownToLine size={16} /> Export experiment
        </Button>
      </div>
      <div className="evaluation-body">
        <div className="eval-provenance">
          <FlaskConical size={17} />
          <div>
            <strong>Measured locally · synthetic labels</strong>
            <p>
              Read-only results. TF-IDF is a lexical control, not Gemini
              embeddings. No generated answers or live model calls.
            </p>
          </div>
          <button onClick={() => setPanel("protocol")}>
            View protocol <ArrowUpRight size={13} />
          </button>
        </div>
        <div className="eval-layout">
          <aside className="eval-runs" aria-label="Evaluation configurations">
            <div className="eval-section-heading">
              <h2>Experiments</h2>
              <span>01</span>
            </div>
            <div className="eval-experiment">
              <span className="eval-small-label">CURRENT · V1</span>
              <h3>LoopDesk policy controls</h3>
              <p>
                96 cases · 31 scenario families
                <br />
                48 dev / 24 calibration / 24 held out
              </p>
              <span className="eval-review-status">Human review pending</span>
            </div>
            <div
              className="eval-config-list"
              role="group"
              aria-label="Select configuration"
            >
              {(Object.keys(configs) as Method[]).map((key) => (
                <button
                  key={key}
                  className={key === method ? "selected" : ""}
                  aria-pressed={key === method}
                  onClick={() => {
                    setMethod(key);
                    setPage(0);
                  }}
                >
                  <span className="eval-config-mark">
                    {key === method ? (
                      <Check size={13} />
                    ) : (
                      <FlaskConical size={13} />
                    )}
                  </span>
                  <span>
                    <strong>{configs[key].name}</strong>
                    <small>{configs[key].detail}</small>
                  </span>
                  <ChevronRight size={13} />
                </button>
              ))}
            </div>
            <div className="eval-run-footnote">
              <p>
                Policy gates stay unchanged.
                <br />
                No candidate is deployed.
              </p>
              <Button
                variant="ghost"
                size="small"
                onClick={() => setPanel("history")}
              >
                Historical benchmark <ArrowUpRight size={13} />
              </Button>
              <Button
                variant="ghost"
                size="small"
                onClick={() =>
                  download(REVIEW, "supportloop-review-pack-v1.json")
                }
              >
                Download review pack
              </Button>
            </div>
          </aside>
          <section className="eval-main" aria-label="Evaluation comparison">
            <div className="eval-comparison-heading">
              <div>
                <div className="eval-small-label">BASELINE → CANDIDATE</div>
                <h2>
                  {method === "keyword"
                    ? "Keyword baseline"
                    : `Keyword / ${configs[method].short}`}
                </h2>
                <p>Same corpus, candidate budget and access/date gates.</p>
              </div>
              <label className="eval-select" htmlFor="eval-split">
                Evaluation split
                <select
                  aria-label="Evaluation split"
                  id="eval-split"
                  value={split}
                  onChange={(e) => {
                    setSplit(e.target.value as Split);
                    setPage(0);
                  }}
                >
                  <option value="test">Held-out families</option>
                  <option value="development">Development</option>
                  <option value="calibration">Calibration</option>
                  <option value="all">All cases · descriptive</option>
                </select>
              </label>
            </div>
            <div className="eval-metrics">
              <Metric
                name="Recall@5"
                value={pct(metrics.recall5)}
                baseline={pct(baseline.recall5)}
                detail={`${metrics.relevant_n} evidence-labeled cases`}
              />
              <Metric
                name="MRR@8"
                value={decimal(metrics.mrr)}
                baseline={decimal(baseline.mrr)}
                detail="First relevant source in top 8"
              />
              <Metric
                name="nDCG@5"
                value={decimal(metrics.ndcg5)}
                baseline={decimal(baseline.ndcg5)}
                detail="Binary relevance · rank discount"
              />
              <Metric
                name="Decision + evidence"
                value={`${metrics.passed}/${metrics.n}`}
                baseline={`${baseline.passed}/${baseline.n}`}
                detail="Exact expected release, not LLM quality"
              />
            </div>
            <div className="eval-interval">
              <Info size={15} />
              <div>
                {interval ? (
                  <>
                    <strong>
                      Paired case-success difference:{" "}
                      {interval.delta >= 0 ? "+" : ""}
                      {(interval.delta * 100).toFixed(1)} percentage points
                    </strong>
                    <p>
                      Exploratory 95% family-bootstrap interval [
                      {(interval.lower * 100).toFixed(1)},{" "}
                      {(interval.upper * 100).toFixed(1)}] pp · {interval.n}{" "}
                      cases / {interval.families} families /{" "}
                      {interval.iterations} resamples. Correlated synthetic
                      queries; not independent evidence.
                    </p>
                  </>
                ) : (
                  <>
                    <strong>
                      {method === "keyword"
                        ? "Baseline configuration"
                        : "All-case summary"}
                    </strong>
                    <p>
                      {method === "keyword"
                        ? "Choose a candidate to inspect its paired interval against the keyword baseline."
                        : "Use an individual split for the predeclared paired comparison. This aggregate is descriptive."}
                    </p>
                  </>
                )}
              </div>
              <button
                className="text-button"
                onClick={() => setPanel("definitions")}
              >
                Metric definitions
              </button>
            </div>
            <div className="eval-table-heading">
              <div>
                <h3>Case explorer</h3>
                <p>
                  Summary cards use the selected split. Filters below affect
                  cases and CSV only.
                </p>
              </div>
              <Button variant="outline" size="small" onClick={csv}>
                <ArrowDownToLine size={14} /> Export filtered CSV
              </Button>
            </div>
            <div className="eval-filters">
              <label className="eval-search">
                <Search size={15} />
                <input
                  value={query}
                  maxLength={80}
                  onChange={(e) => {
                    setQuery(e.target.value);
                    setPage(0);
                  }}
                  aria-label="Search evaluation cases"
                  placeholder="Search case, question or family…"
                />
              </label>
              <label className="eval-filter-label">
                Category
                <select
                  aria-label="Case category"
                  value={category}
                  onChange={(e) => {
                    setCategory(e.target.value);
                    setPage(0);
                  }}
                >
                  <option value="all">All categories</option>
                  {Array.from(new Set(data.cases.map((c) => c.category)))
                    .sort()
                    .map((c) => (
                      <option key={c} value={c}>
                        {words(c)}
                      </option>
                    ))}
                </select>
              </label>
              <label className="eval-filter-label">
                Outcome
                <select
                  aria-label="Case outcome"
                  value={outcome}
                  onChange={(e) => {
                    setOutcome(e.target.value);
                    setPage(0);
                  }}
                >
                  <option value="all">All outcomes</option>
                  <option value="passed">Passed</option>
                  <option value="failed">Failed</option>
                  {Array.from(
                    new Set(
                      data.results
                        .map((r) => r.error)
                        .filter((x): x is string => !!x),
                    ),
                  )
                    .sort()
                    .map((x) => (
                      <option key={x} value={x}>
                        {words(x)}
                      </option>
                    ))}
                </select>
              </label>
            </div>
            <div className="eval-table-wrap">
              <table className="eval-table">
                <thead>
                  <tr>
                    <th>Case / question</th>
                    <th>Expected evidence</th>
                    <th>Outcome</th>
                    <th>
                      <span className="sr-only">Details</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {rows.slice(page * 12, (page + 1) * 12).map((c) => {
                    const r = map.get(c.id)!;
                    return (
                      <tr key={c.id}>
                        <td>
                          <span className="eval-case-id">
                            {c.id} · {words(c.category)}
                          </span>
                          <p>{c.query}</p>
                        </td>
                        <td>
                          {c.expected_sources.join(" + ") ||
                            "Abstain / clarify"}
                        </td>
                        <td>
                          <span
                            className={
                              r.passed
                                ? "eval-outcome passed"
                                : "eval-outcome failed"
                            }
                          >
                            {r.passed ? <Check size={12} /> : <X size={12} />}{" "}
                            {r.passed ? "Passed" : words(r.error ?? "failed")}
                          </span>
                        </td>
                        <td>
                          <button
                            className="eval-case-open"
                            aria-label={`Inspect ${c.id}`}
                            onClick={() => setSelected(c)}
                          >
                            <ChevronRight size={16} />
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              {!rows.length && (
                <div className="eval-empty">
                  <Search size={23} />
                  <h3>No matching cases</h3>
                  <p>Change the category, outcome or search query.</p>
                  <Button variant="outline" onClick={resetFilters}>
                    Clear case filters
                  </Button>
                </div>
              )}
            </div>
            <div className="eval-pagination">
              <span>
                {rows.length
                  ? `${page * 12 + 1}–${Math.min((page + 1) * 12, rows.length)} of ${rows.length}`
                  : "0 cases"}
              </span>
              <div>
                <Button
                  variant="outline"
                  size="small"
                  disabled={page === 0}
                  onClick={() => setPage((p) => p - 1)}
                >
                  Previous cases
                </Button>
                <Button
                  variant="outline"
                  size="small"
                  disabled={(page + 1) * 12 >= rows.length}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next cases
                </Button>
              </div>
            </div>
            <section
              aria-label="Selective escalation shadow"
              className="eval-help"
            >
              <h3>Selective escalation · shadow only</h3>
              <p>
                No calibration threshold qualified under the fixed observed-risk
                rule. The candidate is disabled; the existing runtime heuristic
                remains active. Labels still await human review, and the
                previously inspected test split is descriptive only.
              </p>
              <p>
                Calibration: {SHADOW.comparisons.calibration.baseline.n} cases.
                Brier score, ECE and calibrated percentages are unavailable
                because no probabilistic model was fitted.
              </p>
              <details>
                <summary>
                  Inspect empirical calibration risk and coverage
                </summary>
                <table className="eval-table">
                  <thead>
                    <tr>
                      <th>Lexical cutoff</th>
                      <th>Answered</th>
                      <th>Incorrect</th>
                      <th>Observed risk</th>
                    </tr>
                  </thead>
                  <tbody>
                    {SHADOW.comparisons.calibration.curve.map((row) => (
                      <tr key={row.threshold}>
                        <td>{row.threshold.toFixed(1)}</td>
                        <td>
                          {row.answers}/{row.n}
                        </td>
                        <td>{row.incorrect_answers}</td>
                        <td>
                          {row.selective_risk === null
                            ? "Unavailable"
                            : `${(row.selective_risk * 100).toFixed(1)}%`}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </details>
              <p>
                The offline policy distinguishes answer, ask clarification,
                abstain and escalate. Access/citation vetoes take precedence.
                Reason codes map to existing ticket categories without creating
                tickets or modifying operational traces.
              </p>
              <Button
                variant="outline"
                onClick={() =>
                  download(SHADOW, "supportloop-shadow-uncertainty-v1.json")
                }
              >
                Export shadow assessment
              </Button>
            </section>
            <TwinExplorer />
            <GapExplorer evaluationId={data.id} />
            <IncidentExplorer />
            <ReleaseExplorer />
            <div className="eval-scope-note">
              <BookOpen size={16} />
              <p>
                Labels were authored by the agent and await human review. These
                held-out families belong to this workflow; the runtime was
                previously developed against related policies. No independent
                benchmark, action-safety score or generated-answer improvement
                is claimed.
              </p>
            </div>
          </section>
        </div>
      </div>
      {selected && result && (
        <Modal
          title={`Case ${selected.id}`}
          wide
          onClose={() => setSelected(null)}
        >
          <div className="eval-case-detail">
            <span
              className={
                result.passed ? "eval-outcome passed" : "eval-outcome failed"
              }
            >
              {result.passed ? "Passed" : words(result.error ?? "failed")}
            </span>
            <h3>{selected.query}</h3>
            <p className="fine-print">
              {selected.split} · family {selected.family} · permitted tiers{" "}
              {selected.tiers.join(", ")} · policy date {selected.on}
            </p>
            <div className="eval-expectations">
              <div>
                <h4>Expected</h4>
                <p>{selected.expected_decision}</p>
                <strong>
                  {selected.expected_sources.join(" + ") ||
                    "No released evidence"}
                </strong>
              </div>
              <div>
                <h4>{configs[method].name}</h4>
                <p>
                  {result.decision}{" "}
                  <small>(runtime: {result.runtime_decision})</small>
                </p>
                <strong>
                  {result.actual_sources.join(" + ") || "No released evidence"}
                </strong>
                <p>
                  Canonical citations:{" "}
                  {result.canonical ? "valid / none invalid" : "failed"}
                </p>
              </div>
            </div>
            <div className="eval-rank-columns">
              <RankList
                title="Keyword baseline · top 8"
                result={baseMap.get(selected.id)!}
                expected={selected.expected_sources}
              />
              <RankList
                title={`${configs[method].short} · top 8`}
                result={result}
                expected={selected.expected_sources}
              />
            </div>
            <p className="fine-print">
              Rank scores have method-specific units, not calibrated confidence.
              Restricted policy text and private account data are excluded from
              this artifact. No action or generated answer was evaluated.
            </p>
            <Button
              variant="outline"
              onClick={() =>
                download(
                  {
                    case: selected,
                    baseline: baseMap.get(selected.id),
                    candidate: result,
                  },
                  `${selected.id}-${method}.json`,
                )
              }
            >
              Export this case
            </Button>
          </div>
        </Modal>
      )}
      {panel && (
        <Modal
          title={
            panel === "definitions"
              ? "Metric definitions & limits"
              : panel === "history"
                ? "Historical development benchmark"
                : panel === "corpus"
                  ? "Corpus and source scope"
                  : "Frozen experiment protocol"
          }
          wide
          onClose={() => setPanel(null)}
        >
          {panel === "definitions" ? (
            <div className="eval-help">
              <p>
                All metrics describe retrieval and the existing deterministic
                release gates. No generative answer or account action is
                executed.
              </p>
              <dl>
                <dt>Recall@5</dt>
                <dd>
                  Mean fraction of expected source IDs in the first five
                  candidates. Denominator: {metrics.relevant_n} cases with
                  nonempty expected evidence. Unanswerable cases are excluded.
                </dd>
                <dt>MRR@8 / nDCG@5</dt>
                <dd>
                  Mean reciprocal rank of the first relevant candidate within
                  eight; binary-relevance discounted gain within five,
                  normalized by ideal gain. Same evidence-labeled denominator.
                </dd>
                <dt>Decision + evidence</dt>
                <dd>
                  Exact normalized decision and expected released IDs, with
                  canonical citations. Denominator: all {metrics.n}{" "}
                  selected-split cases. Runtime “grounded” is normalized to
                  “answer.” This is not generated-answer accuracy.
                </dd>
                <dt>Citation correctness</dt>
                <dd>
                  {pct(metrics.citation_correctness)} over {metrics.citation_n}{" "}
                  emitted citations. Undefined when none are emitted; abstention
                  is not counted as a correct citation.
                </dd>
                <dt>Abstention precision / recall</dt>
                <dd>
                  {pct(metrics.abstention_precision)} /{" "}
                  {pct(metrics.abstention_recall)}. Predicted abstentions:{" "}
                  {metrics.abstained_n}; expected abstentions:{" "}
                  {metrics.expected_abstention_n}. Any non-answer is an
                  abstention for these two metrics.
                </dd>
                <dt>Unmeasured</dt>
                <dd>
                  Generated-answer quality, unsafe-action count, end-to-end
                  final-state success and live model usage/tokens. Provider
                  requests in this offline runner: {data.provider_requests};
                  tokens unavailable.
                </dd>
              </dl>
              <p>
                Intervals resample whole scenario families with replacement,
                preserving baseline/candidate pairs. Only 8 test families:
                intervals are exploratory and cannot establish independent
                improvement.
              </p>
            </div>
          ) : panel === "history" ? (
            <div className="eval-help">
              <p>
                This is a separate 50-case same-author public retrieval/release
                experiment from the earlier prototype. It is not comparable with
                the new 96-case corpus/split experiment.
              </p>
              <div className="eval-expectations">
                {HISTORY.runs.map((run) => (
                  <div key={run.label}>
                    <h4>{run.label}</h4>
                    <strong>
                      {run.passed}/{run.total}
                    </strong>
                    <p>{run.scope}</p>
                    <p className="mono">{run.source_sha256.slice(0, 16)}…</p>
                  </div>
                ))}
              </div>
              <p>
                No new model execution was performed to import these historical
                summaries.
              </p>
              <Button
                variant="outline"
                onClick={() =>
                  download(HISTORY, "supportloop-historical-provenance.json")
                }
              >
                Export historical provenance
              </Button>
            </div>
          ) : (
            <div className="eval-help">
              <p>
                {panel === "corpus"
                  ? "The unchanged 24-chunk corpus is filtered for permissions, effective interval and current version before ranking. Only source IDs, versions, scores and synthetic case labels enter this public report; restricted policy text is excluded."
                  : data.provenance}
              </p>
              <dl>
                <dt>Dataset / policy snapshot</dt>
                <dd>
                  96 cases · 31 families · policy fixture date November 28,
                  2026, with an explicit pre-effective-date family.
                </dd>
                <dt>Lexical scorer</dt>
                <dd>
                  PostgreSQL {data.backend_version}, English OR-query
                  ts_rank_cd, matching the runtime scorer. TF-IDF uses
                  corpus-only raw counts, smoothed IDF and L2 normalization;
                  fixed RRF constant 60; eight candidates. Methods are frozen;
                  no runtime policy was changed.
                </dd>
                <dt>Reproduction</dt>
                <dd>
                  Local sequential CLI under scripts/flagship/evaluation;
                  recorded protocol/config/source hashes, per-case JSONL and
                  CSV. Timings are separate nondeterministic local measurements,
                  not provider latency.
                </dd>
                <dt>Local retrieval / gate timing</dt>
                <dd>
                  {configs[method].short}: p50{" "}
                  {TIMING.methods[method].p50_ms.toFixed(3)} ms / p95{" "}
                  {TIMING.methods[method].p95_ms.toFixed(3)} ms;{" "}
                  {TIMING.methods[method].n} sequential samples. Shared scorer
                  time is charged to each method. Excludes startup, corpus fit
                  and provider/network/E2E latency; timing is a separate
                  nondeterministic artifact.
                </dd>
                <dt>Review</dt>
                <dd>
                  Human review pending. Agent authoring and automated checks are
                  not independent review. The first evaluator run exposed a
                  date/decision normalization defect; it is retained as invalid
                  evidence, and corrected runs are disclosed as repeated
                  evaluation of the same frozen holdout without parameter
                  tuning.
                </dd>
              </dl>
              <div className="eval-hashes">
                <p>
                  Dataset <code>{data.protocol.dataset_sha256}</code>
                </p>
                <p>
                  Corpus <code>{data.protocol.corpus_sha256}</code>
                </p>
                <p>
                  Evaluator <code>{data.protocol.core_sha256}</code>
                </p>
              </div>
              <ul>
                {data.limitations.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
              <Button
                variant="outline"
                onClick={() =>
                  download(
                    data.protocol,
                    "supportloop-evaluation-protocol.json",
                  )
                }
              >
                Export frozen protocol
              </Button>
            </div>
          )}
        </Modal>
      )}
    </AppShell>
  );
}
function Metric({
  name,
  value,
  baseline,
  detail,
}: {
  name: string;
  value: string;
  baseline: string;
  detail: string;
}) {
  return (
    <div className="eval-metric">
      <h3>{name}</h3>
      <strong>{value}</strong>
      <p>Baseline {baseline}</p>
      <small>{detail}</small>
    </div>
  );
}
function RankList({
  title,
  result,
  expected,
}: {
  title: string;
  result: Result;
  expected: string[];
}) {
  return (
    <div>
      <h4>{title}</h4>
      <ol className="eval-ranking">
        {result.ranking.map((row, index) => (
          <li key={`${row.id}:${row.version}`}>
            <span>{index + 1}</span>
            <strong>
              {row.id} <small>v{row.version}</small>
            </strong>
            {expected.includes(row.id) && (
              <Check size={13} aria-label="Expected evidence" />
            )}
            <code>{row.score.toFixed(4)}</code>
          </li>
        ))}
      </ol>
      {!result.ranking.length && (
        <p className="fine-print">
          No sources eligible for this date and access scope.
        </p>
      )}
    </div>
  );
}
