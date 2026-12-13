// Browser-local metadata is never authority, and never stores transcript or codes.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import ts from "typescript";
const values = new Map();
let unavailable = false;
const context = vm.createContext({
  localStorage: {
    getItem: (key) => {
      if (unavailable) throw new Error("storage blocked");
      return values.get(key) ?? null;
    },
    setItem: (key, value) => {
      if (unavailable) throw new Error("storage blocked");
      values.set(key, value);
    },
  },
  Date,
  JSON,
});
const code = ts.transpileModule(
  fs.readFileSync("apps/web/src/history.ts", "utf8"),
  {
    compilerOptions: {
      target: ts.ScriptTarget.ES2022,
      module: ts.ModuleKind.ES2022,
    },
  },
).outputText;
const module = new vm.SourceTextModule(code, { context });
await module.link(() => {
  throw new Error("Unexpected runtime dependency");
});
await module.evaluate();
const { readHistory, rememberSession, forgetSession } = module.namespace;
const key = "supportloop.history.v1";
const session = (n) => ({
  id: `00000000-0000-4000-8000-${String(n).padStart(12, "0")}`,
  scenario: { title: "Refund after cancellation", name: "Mira Vale" },
  expires_at: new Date(Date.now() + 60000).toISOString(),
  updated_at: new Date().toISOString(),
  messages: [{ text: "SYNTHETIC-PRIVATE-TRANSCRIPT" }],
  proposal: { code: "SYNTHETIC-CHALLENGE" },
});
for (let i = 0; i < 30; i++) rememberSession(session(i));
assert.equal(readHistory().length, 24);
assert.ok(!values.get(key).includes("PRIVATE-TRANSCRIPT"));
assert.ok(!values.get(key).includes("CHALLENGE"));
rememberSession(session(29));
assert.equal(readHistory().length, 24);
forgetSession(session(29).id);
assert.equal(readHistory().length, 23);
const expired = {
  id: session(0).id,
  title: "expired",
  customer: "fictional",
  expires: "2000-01-01",
  updated: "2000-01-01",
};
values.set(
  key,
  JSON.stringify([
    expired,
    { ...expired, expires: session(0).expires_at, id: "untrusted-invalid-id" },
  ]),
);
assert.equal(readHistory().length, 0);
assert.equal(values.get(key), "[]");
values.set(key, "malformed");
assert.equal(readHistory().length, 0);
unavailable = true;
assert.equal(readHistory().length, 0);
assert.equal(rememberSession(session(1)).length, 1);
console.log(
  "PASS: 24-entry cap, deduplication/removal, expired/invalid pruning, metadata-only storage, malformed/unavailable storage fallback.",
);
