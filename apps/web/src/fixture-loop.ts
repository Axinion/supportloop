// Tab-scoped synthetic review only. Nothing in this store grants API authority.
import { useEffect, useState } from "react";
import CATALOG from "./fixtures/notice-catalog.json";
import RECEIPT from "./fixtures/release-v1.json";
export const LOOP_KEY = "supportloop.fixture-loop.v1";
const event = "supportloop-fixture-loop";
const gaps = [
  "gap-f5bddf722e6c",
  "gap-b0f9513a9f64",
  "gap-cf87c4b72288",
  "gap-241e4c08899d",
  "gap-2f2804d5904e",
  "gap-5c88b3d8fe5a",
  "gap-c1d356d29988",
];
export type LoopState = {
  version: 1;
  gap: string | null;
  notices: string[];
  stage:
    | "draft"
    | "validated"
    | "approved_demo"
    | "released_demo"
    | "rolled_back";
  evaluation: string | null;
};
const empty = (): LoopState => ({
  version: 1,
  gap: null,
  notices: [],
  stage: "draft",
  evaluation: null,
});
export function readLoop(): LoopState {
  try {
    const raw = sessionStorage.getItem(LOOP_KEY);
    if (!raw || raw.length > 4096) return empty();
    const x = JSON.parse(raw);
    if (
      !x ||
      Object.keys(x).sort().join() !== "evaluation,gap,notices,stage,version" ||
      x.version !== 1 ||
      !(x.gap === null || gaps.includes(x.gap)) ||
      !Array.isArray(x.notices) ||
      x.notices.length > CATALOG.length ||
      new Set(x.notices).size !== x.notices.length ||
      x.notices.some(
        (n: unknown) =>
          typeof n !== "string" || !CATALOG.some((a) => a.id === n),
      ) ||
      ![
        "draft",
        "validated",
        "approved_demo",
        "released_demo",
        "rolled_back",
      ].includes(x.stage) ||
      !(x.evaluation === null || x.evaluation === RECEIPT.evaluation_id)
    )
      return empty();
    if (
      x.stage !== "draft" &&
      (x.gap !== RECEIPT.gap_id || x.evaluation !== RECEIPT.evaluation_id)
    )
      return empty();
    return x as LoopState;
  } catch {
    return empty();
  }
}
export function writeLoop(next: LoopState): boolean {
  try {
    sessionStorage.setItem(LOOP_KEY, JSON.stringify(next));
    window.dispatchEvent(new Event(event));
    return true;
  } catch {
    try {
      sessionStorage.removeItem(LOOP_KEY);
    } catch {
      /* Storage denied: read also fails closed. */
    }
    window.dispatchEvent(new Event(event));
    return false;
  }
}
export function selectGap(gap: string) {
  return writeLoop({ ...readLoop(), gap, stage: "draft", evaluation: null });
}
export function reviewNotice(id: string, approved: boolean) {
  const s = readLoop();
  if (!CATALOG.some((n) => n.id === id)) return false;
  return writeLoop({
    ...s,
    notices: approved
      ? [...new Set([...s.notices, id])]
      : s.notices.filter((n) => n !== id),
  });
}
export function useFixtureLoop() {
  const [value, setValue] = useState(readLoop);
  useEffect(() => {
    const update = () => setValue(readLoop());
    window.addEventListener(event, update);
    window.addEventListener("storage", update);
    return () => {
      window.removeEventListener(event, update);
      window.removeEventListener("storage", update);
    };
  }, []);
  return value;
}
export function noticeFor(question: string, hour: number) {
  if (!Number.isFinite(hour) || hour < 0 || hour > 71) return "";
  const s = readLoop();
  const notice = CATALOG.find(
    (n) =>
      s.notices.includes(n.id) &&
      hour >= n.from &&
      hour <= n.to &&
      new RegExp(`\\b${n.feature}\\b`, "i").test(question),
  );
  return notice
    ? `Simulated approved public status (${notice.id}, hours ${notice.from}–${notice.to}): ${notice.feature} reports are under investigation. No causal claim. Account permissions, refunds and exact confirmation rules remain unchanged.`
    : "";
}
export function releasedSource() {
  return readLoop().stage === "released_demo" ? RECEIPT.document : null;
}
