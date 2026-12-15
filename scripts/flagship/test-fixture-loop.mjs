// Deterministic browser-store negative cases without starting Chrome or a server.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import ts from "typescript";
const values = new Map();
let denied = false;
let count = 0;
const context = vm.createContext({
  sessionStorage: {
    getItem: (k) => {
      if (denied) throw Error("denied");
      return values.get(k) ?? null;
    },
    setItem: (k, v) => {
      if (denied) throw Error("denied");
      values.set(k, v);
    },
    removeItem: (k) => values.delete(k),
  },
  window: {
    dispatchEvent: () => {},
    addEventListener: () => {},
    removeEventListener: () => {},
  },
  Event: class {
    constructor(type) {
      this.type = type;
    }
  },
  JSON,
  Number,
  RegExp,
  Set,
});
const catalog = JSON.parse(
  fs.readFileSync("apps/web/src/fixtures/notice-catalog.json", "utf8"),
);
const receipt = JSON.parse(
  fs.readFileSync("apps/web/src/fixtures/release-v1.json", "utf8"),
);
const source = new vm.SourceTextModule(
  ts.transpileModule(fs.readFileSync("apps/web/src/fixture-loop.ts", "utf8"), {
    compilerOptions: {
      target: ts.ScriptTarget.ES2022,
      module: ts.ModuleKind.ES2022,
    },
  }).outputText,
  { context },
);
await source.link(async (spec) => {
  let exports =
    spec === "react"
      ? { useEffect: () => {}, useState: () => {} }
      : { default: spec.includes("notice-catalog") ? catalog : receipt };
  let m = new vm.SyntheticModule(
    Object.keys(exports),
    function () {
      for (const [k, v] of Object.entries(exports)) this.setExport(k, v);
    },
    { context },
  );
  return m;
});
await source.evaluate();
const api = source.namespace;
const key = api.LOOP_KEY;
const check = (condition) => {
  assert.ok(condition);
  count++;
};
check(api.readLoop().stage === "draft");
for (const value of [
  "{",
  "null",
  "[]",
  '"text"',
  "x".repeat(4097),
  JSON.stringify({
    version: 1,
    gap: null,
    notices: [],
    stage: "released_demo",
    evaluation: null,
  }),
  JSON.stringify({
    version: 1,
    gap: null,
    notices: ["fake"],
    stage: "draft",
    evaluation: null,
  }),
  JSON.stringify({
    version: 1,
    gap: null,
    notices: [],
    stage: "draft",
    evaluation: null,
    text: "<script>alert(1)</script>",
  }),
]) {
  values.set(key, value);
  check(
    api.readLoop().stage === "draft" && api.readLoop().notices.length === 0,
  );
}
values.clear();
check(api.reviewNotice("rate-exports-41", true));
check(api.noticeFor("Are exports affected?", 41).includes("rate-exports-41"));
for (const [q, h] of [
  ["refund", 41],
  ["exports", 71],
  ["exports", NaN],
  ["exports", Infinity],
  ["exports", -1],
  ["myexports", 41],
])
  check(api.noticeFor(q, h) === "");
check(api.reviewNotice("rate-exports-41", false));
check(api.noticeFor("exports", 41) === "");
check(api.reviewNotice("unknown", true) === false);
api.writeLoop({
  version: 1,
  gap: receipt.gap_id,
  notices: [],
  stage: "released_demo",
  evaluation: receipt.evaluation_id,
});
check(api.releasedSource().id === "DEMO-BACKUP");
api.selectGap(receipt.gap_id);
check(api.releasedSource() === null);
denied = true;
check(api.readLoop().notices.length === 0);
check(api.reviewNotice("rate-exports-41", true) === false);
check(api.releasedSource() === null);
console.log(
  `PASS: ${count} defensive fixture store assertions; no browser/API/model.`,
);
