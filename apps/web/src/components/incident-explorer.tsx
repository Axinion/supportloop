import { readLoop, reviewNotice } from "../fixture-loop";
import { useState } from "react";
import RAW from "../fixtures/incidents-v1.json?raw";
import { Button } from "./ui/button";
type Alert = {
  id: string;
  feature: string;
  hour: number;
  time: string;
  severity: string;
  ticket_ids: string[];
  release_correlation: string;
};
type Point = {
  feature: string;
  hour: number;
  volume: number | null;
  errors: number | null;
  rate?: number;
  baseline: number | null;
  threshold: number | null;
  alert: boolean;
};
type Metric = {
  precision: number | null;
  recall: number | null;
  false_alerts_per_day: number;
  detection_delay_hours: number[];
  alert_events: number;
};
const report = JSON.parse(RAW) as {
  methods: Record<
    string,
    { alerts: Alert[]; series: Point[]; metrics: Metric }
  >;
  stream: {
    tickets: { id: string; summary: string; time: string; feature: string }[];
  };
};
const original = [
  ...report.methods.rate.alerts,
  ...report.methods.fixed.alerts,
];
export function IncidentExplorer() {
  const [alerts, setAlerts] = useState(original);
  const [id, setId] = useState(original[0]?.id ?? "");
  const [states, setStates] = useState<Record<string, string>>(() =>
    Object.fromEntries(readLoop().notices.map((id) => [id, "verified_demo"])),
  );
  const [approved, setApproved] = useState<Record<string, boolean>>(() =>
    Object.fromEntries(readLoop().notices.map((id) => [id, true])),
  );
  const [checked, setChecked] = useState(false);
  const [history, setHistory] = useState<string[]>([]);
  const [target, setTarget] = useState("");
  const [question, setQuestion] = useState("Is exports affected?");
  const [hour, setHour] = useState(original[0]?.hour ?? 0);
  const current = alerts.find((a) => a.id === id);
  const state = states[id] ?? "suspected";
  const locked = history.length >= 40;
  const [storageError, setStorageError] = useState("");
  function transition(next: string) {
    if (!current || locked) return;
    reviewNotice(id, false);
    setStates((s) => ({ ...s, [id]: next }));
    setApproved((a) => ({ ...a, [id]: false }));
    setChecked(false);
    setHistory((h) => [...h, `${id}: ${next} (local simulation)`]);
  }
  function approve() {
    if (!current || state !== "verified_demo" || !checked || locked) return;
    if (!reviewNotice(id, true)) {
      setStorageError(
        "Browser storage unavailable; cross-workspace notice was not saved.",
      );
      return;
    }
    setStorageError("");
    setApproved((a) => ({ ...a, [id]: true }));
    setHistory((h) => [
      ...h,
      `${id}: approved public notice (simulation only)`,
    ]);
  }
  function merge() {
    if (!current || !target || locked) return;
    const other = alerts.find((a) => a.id === target);
    if (
      !other ||
      other.feature !== current.feature ||
      Math.abs(other.hour - current.hour) > 3
    )
      return;
    reviewNotice(id, false);
    reviewNotice(target, false);
    setAlerts((a) =>
      a
        .filter((x) => x.id !== id)
        .map((x) =>
          x.id === target
            ? {
                ...x,
                ticket_ids: [
                  ...new Set([...x.ticket_ids, ...current.ticket_ids]),
                ],
              }
            : x,
        ),
    );
    setStates((s) => ({ ...s, [id]: "merged", [target]: "suspected" }));
    setApproved((s) => ({ ...s, [id]: false, [target]: false }));
    setHistory((h) => [
      ...h,
      `${id}: merged into ${target}; verification invalidated`,
    ]);
    setId(target);
    setChecked(false);
    setTarget("");
  }
  const valid =
    current &&
    approved[id] &&
    state === "verified_demo" &&
    Number.isFinite(hour) &&
    hour >= current.hour &&
    hour <= current.hour + 6 &&
    new RegExp(`\\b${current.feature}\\b`, "i").test(question);
  const response = valid
    ? `Simulated verified status: ${current.feature} reports are under investigation in this fixture window. This notice does not change account permissions, refund eligibility or confirmation requirements.`
    : "No matching approved public notice in this simulated context. Existing policies remain authoritative.";
  function save() {
    const data = {
      provenance:
        "synthetic incident review; no publication or real customer notification",
      states,
      approved,
      history,
      notice: current
        ? {
            feature: current.feature,
            tier: "public",
            from_hour: current.hour,
            to_hour: current.hour + 6,
            approved_demo: !!approved[id],
            release_correlation: current.release_correlation,
          }
        : null,
      preview_response: response,
      operational_writes: 0,
    };
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "supportloop-incident-review.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return (
    <section className="eval-help" aria-label="Incident intelligence">
      <h3>Incident intelligence · seeded simulation</h3>
      <p>
        72 hourly windows: diurnal volume, ordinary demand spike, one labeled
        exports incident, release timing, missing windows and low-volume noise.
        No real outage, customer ticket or causal diagnosis is claimed.
      </p>
      <div className="eval-table-wrap">
        <table className="eval-table">
          <thead>
            <tr>
              <th>Detector</th>
              <th>Precision / recall</th>
              <th>False alerts/day</th>
              <th>Delay hours</th>
            </tr>
          </thead>
          <tbody>
            {["fixed", "rate"].map((m) => (
              <tr key={m}>
                <td>
                  {m === "rate"
                    ? "Rolling rate median/MAD"
                    : "Fixed error count"}
                </td>
                <td>
                  {report.methods[m].metrics.precision?.toFixed(3) ??
                    "Unavailable"}{" "}
                  /{" "}
                  {report.methods[m].metrics.recall?.toFixed(3) ??
                    "Unavailable"}
                </td>
                <td>
                  {report.methods[m].metrics.false_alerts_per_day.toFixed(3)}
                </td>
                <td>
                  {report.methods[m].metrics.detection_delay_hours.join(", ") ||
                    "Not detected"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        Rates normalize error counts by feature ticket volume. Both controls
        require 12 warmup windows, volume≥30, errors≥6, two-window persistence
        and six-hour cooldown. Rate cutoff is median + max(0.03, 6×MAD). Missing
        windows reset persistence; they are not filled with zero.
      </p>
      <label>
        Suspected incident
        <select
          aria-label="Incident selection"
          value={id}
          onChange={(e) => {
            setId(e.target.value);
            setChecked(false);
            setTarget("");
          }}
        >
          {alerts.map((a) => (
            <option key={a.id} value={a.id}>
              {a.id} · {states[a.id] ?? "suspected"}
            </option>
          ))}
        </select>
      </label>
      {current && (
        <>
          <p>
            {current.time} · feature {current.feature} · severity{" "}
            {current.severity}. Release correlation:{" "}
            {current.release_correlation}. Temporal association is not
            causality.
          </p>
          <p>
            Related synthetic evidence: {current.ticket_ids.join(", ")}. Alerts
            from two detectors can describe the same incident; they are not
            independent events.
          </p>
          <div className="ticket-actions">
            <Button
              variant="outline"
              disabled={locked}
              onClick={() => transition("triaged")}
            >
              Triage simulated incident
            </Button>
            <Button
              variant="outline"
              disabled={locked}
              onClick={() => transition("dismissed")}
            >
              Dismiss simulated incident
            </Button>
            <Button
              variant="outline"
              disabled={locked || state !== "triaged"}
              onClick={() => transition("verified_demo")}
            >
              Verify simulated incident
            </Button>
          </div>
          <label>
            Merge duplicate detector observation
            <select
              aria-label="Incident merge target"
              value={target}
              onChange={(e) => setTarget(e.target.value)}
            >
              <option value="">Choose same-feature nearby alert</option>
              {alerts
                .filter(
                  (a) =>
                    a.id !== id &&
                    a.feature === current.feature &&
                    Math.abs(a.hour - current.hour) <= 3,
                )
                .map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.id}
                  </option>
                ))}
            </select>
          </label>
          <Button
            variant="outline"
            disabled={locked || !target}
            onClick={merge}
          >
            Merge incident observations
          </Button>
          <p>
            Notice proposal: public tier, {current.feature} only, simulation
            hours {current.hour}–{current.hour + 6}. No account-policy override.
            Approval carries this fixed notice to the offline customer/agent
            context in this tab only. Nothing is published to the live app.
          </p>
          <label>
            <input
              type="checkbox"
              checked={checked}
              onChange={(e) => setChecked(e.target.checked)}
            />{" "}
            I reviewed this synthetic public notice, feature and time window.
            This is a simulated approval.
          </label>
          <Button
            variant="outline"
            disabled={locked || state !== "verified_demo" || !checked}
            onClick={approve}
          >
            Approve simulated notice
          </Button>
          <p role="status">
            Incident state: {state}; notice{" "}
            {approved[id] ? "approved in simulation" : "not approved"}.
          </p>
          <p role="status">{storageError}</p>
          <a href="/?mode=fixture">Open offline customer and agent context</a>
          <h4>Agent context and customer response preview</h4>
          <p>
            Agent context:{" "}
            {valid
              ? `verified simulated ${current.feature} notice`
              : "no applicable approved public notice"}
            . This local preview does not modify stored conversations.
          </p>
          <label>
            Customer question
            <input
              aria-label="Incident customer question"
              value={question}
              maxLength={200}
              onChange={(e) => setQuestion(e.target.value)}
            />
          </label>
          <label>
            Simulation hour
            <input
              aria-label="Incident simulation hour"
              type="number"
              min={0}
              max={71}
              value={hour}
              onChange={(e) => setHour(Number(e.target.value))}
            />
          </label>
          <p aria-label="Incident response preview">{response}</p>
          <IncidentPlot
            points={report.methods.rate.series.filter(
              (w) => w.feature === current.feature,
            )}
          />
          <details>
            <summary>Inspect feature timeline and baseline</summary>
            <div className="eval-table-wrap">
              <table className="eval-table">
                <thead>
                  <tr>
                    <th>Hour</th>
                    <th>Errors / volume</th>
                    <th>Baseline rate</th>
                    <th>Threshold</th>
                  </tr>
                </thead>
                <tbody>
                  {report.methods.rate.series
                    .filter((w) => w.feature === current.feature)
                    .map((w) => (
                      <tr key={w.hour}>
                        <td>
                          {w.hour}
                          {w.alert ? " · alert" : ""}
                        </td>
                        <td>
                          {w.errors === null
                            ? "Missing"
                            : `${w.errors}/${w.volume}`}
                        </td>
                        <td>{w.baseline?.toFixed(3) ?? "Unavailable"}</td>
                        <td>{w.threshold?.toFixed(3) ?? "Unavailable"}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </details>
          <Button variant="outline" onClick={save}>
            Export incident review
          </Button>
          <ol>
            {history.map((h, i) => (
              <li key={i}>{h}</li>
            ))}
          </ol>
        </>
      )}
    </section>
  );
}

function IncidentPlot({ points }: { points: Point[] }) {
  const max = Math.max(
    0.05,
    ...points.flatMap((p) => [p.rate ?? 0, p.baseline ?? 0, p.threshold ?? 0]),
  );
  function path(field: "rate" | "baseline" | "threshold") {
    let active = false;
    return points
      .map((p) => {
        const value = p[field];
        if (value === null || value === undefined) {
          active = false;
          return "";
        }
        const cmd = active ? "L" : "M";
        active = true;
        return `${cmd}${20 + p.hour * 4.5},${110 - (value / max) * 80}`;
      })
      .join(" ");
  }
  return (
    <figure style={{ margin: "18px 0" }}>
      <figcaption>
        Observed feature rate (red), rolling baseline (blue), threshold (gray).
        Missing windows break lines; percentages are observed rates, not
        confidence.
      </figcaption>
      <svg
        role="img"
        aria-label="Synthetic incident rate timeline"
        viewBox="0 0 360 140"
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        <title>
          72 hourly synthetic windows; observed errors divided by ticket volume
        </title>
        <path d="M20 25V110H342" fill="none" stroke="var(--line)" />
        <text x="0" y="22" fill="var(--secondary)" fontSize="9">
          {(max * 100).toFixed(0)}%
        </text>
        <text x="0" y="113" fill="var(--secondary)" fontSize="9">
          0%
        </text>
        <text x="20" y="130" fill="var(--secondary)" fontSize="9">
          hour 0
        </text>
        <text x="300" y="130" fill="var(--secondary)" fontSize="9">
          hour 71
        </text>
        <path
          d={path("rate")}
          fill="none"
          stroke="var(--danger)"
          strokeWidth="2"
        />
        <path
          d={path("baseline")}
          fill="none"
          stroke="var(--accent)"
          strokeWidth="1.5"
        />
        <path
          d={path("threshold")}
          fill="none"
          stroke="var(--secondary)"
          strokeDasharray="4 3"
        />
      </svg>
    </figure>
  );
}
