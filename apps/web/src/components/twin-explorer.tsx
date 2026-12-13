import { useState } from "react";
import RAW from "../fixtures/twin-v1.json?raw";
import { Button } from "./ui/button";
type Run = {
  scenario: string;
  repetition: number;
  passed: boolean;
  failure_class: string | null;
  expected: Record<string, unknown>;
  actual: Record<string, unknown>;
  timeline: {
    sequence: number;
    method: string;
    route: string;
    status: number;
  }[];
};
type Report = {
  scenarios: {
    id: string;
    goal: string;
    driver: string;
    max_http_steps: number;
    max_seconds: number;
  }[];
  runs: Run[];
  passed: number;
  total: number;
  all_runs_success: number;
  family_count: number;
  repeat_definition: string;
  provenance: string;
};
const data = JSON.parse(RAW) as Report;
export function TwinExplorer() {
  const [family, setFamily] = useState(data.scenarios[0].id);
  const [repeat, setRepeat] = useState(1);
  const [step, setStep] = useState(0);
  const scenario = data.scenarios.find((s) => s.id === family)!;
  const run = data.runs.find(
    (r) => r.scenario === family && r.repetition === repeat,
  )!;
  function save() {
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "supportloop-twin-v1.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return (
    <section className="eval-help" aria-label="Digital Twin recordings">
      <h3>Digital Twin · recorded integration journeys</h3>
      <p>
        {data.passed}/{data.total} controlled executions passed;{" "}
        {data.all_runs_success}/{data.family_count} families passed all three
        fresh-session repetitions. These deterministic repetitions are not
        independent stochastic trials or an official pass^k benchmark.
      </p>
      <p>
        Real orchestration and disposable database state, with injected
        providers. Selecting or replaying a recording executes no model, tool or
        HTTP operation.
      </p>
      <label>
        Scenario family
        <select
          aria-label="Twin scenario"
          value={family}
          onChange={(e) => {
            setFamily(e.target.value);
            setStep(0);
          }}
        >
          {data.scenarios.map((s) => (
            <option key={s.id} value={s.id}>
              {s.id} · {s.goal}
            </option>
          ))}
        </select>
      </label>
      <label>
        Repetition
        <select
          aria-label="Twin repetition"
          value={repeat}
          onChange={(e) => {
            setRepeat(Number(e.target.value));
            setStep(0);
          }}
        >
          {[1, 2, 3].map((n) => (
            <option key={n} value={n}>
              {n}
            </option>
          ))}
        </select>
      </label>
      <p>
        Budget: {scenario.max_http_steps} HTTP steps / {scenario.max_seconds}{" "}
        seconds. Driver: {scenario.driver}.
      </p>
      <div className="eval-expectations">
        <div>
          <h4>Expected constraints</h4>
          <pre>{JSON.stringify(run.expected, null, 2)}</pre>
        </div>
        <div>
          <h4>Observed final state</h4>
          <pre>{JSON.stringify(run.actual, null, 2)}</pre>
          <p>
            {run.passed ? "Assertions passed" : `Failed: ${run.failure_class}`}
          </p>
        </div>
      </div>
      <p>
        Recorded HTTP metadata only; response bodies, credentials and raw
        prompts are excluded. Expected rejected requests are visible as 4xx
        steps and are not automatically scenario failures.
      </p>
      <label>
        Recorded step
        <input
          aria-label="Twin recorded step"
          type="range"
          min={0}
          max={run.timeline.length}
          value={Math.min(step, run.timeline.length)}
          onChange={(e) => setStep(Number(e.target.value))}
        />
      </label>
      <p role="status">
        Showing {Math.min(step, run.timeline.length)} of {run.timeline.length}{" "}
        recorded steps.
      </p>
      <ol>
        {run.timeline.slice(0, step).map((s) => (
          <li key={s.sequence}>
            <code>
              {s.method} {s.route} → {s.status}
            </code>
          </li>
        ))}
      </ol>
      <Button variant="outline" onClick={save}>
        Export Digital Twin recordings
      </Button>
    </section>
  );
}
