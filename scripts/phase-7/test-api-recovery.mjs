import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import ts from "typescript";
const code = ts.transpileModule(
  fs.readFileSync("apps/web/src/api.ts", "utf8"),
  {
    compilerOptions: {
      target: ts.ScriptTarget.ES2022,
      module: ts.ModuleKind.ES2022,
    },
  },
).outputText;
let handle;
const context = vm.createContext({
  fetch: (...args) => handle(...args),
  AbortSignal,
  Error,
});
const mod = new vm.SourceTextModule(code, { context });
await mod.link(() => {
  throw new Error("Unexpected runtime import");
});
await mod.evaluate();
const { api, ApiError } = mod.namespace;
handle = async () =>
  new Response("<html>Starting service</html>", {
    status: 200,
    headers: { "Content-Type": "text/html" },
  });
await assert.rejects(
  api("/api/scenarios"),
  (e) =>
    e instanceof ApiError && e.status === 503 && /starting/.test(e.message),
);
handle = async () =>
  new Response(JSON.stringify({ detail: "Retry in 30 seconds." }), {
    status: 429,
    headers: { "Retry-After": "30" },
  });
await assert.rejects(
  api("/api/scenarios"),
  (e) => e.status === 429 && e.retryAfter === 30,
);
handle = async () => {
  throw new Error("simulated private transport details");
};
await assert.rejects(
  api("/api/scenarios"),
  (e) =>
    e.status === 0 &&
    !e.message.includes("private") &&
    /waking/.test(e.message),
);
handle = async () => Response.json({ id: "synthetic" });
assert.equal((await api("/api/sessions/synthetic")).id, "synthetic");
console.log(
  "Passed HTML cold-start, Retry-After, sanitized network failure and valid JSON recovery.",
);
