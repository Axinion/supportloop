// Exercises the real live React hooks against a disposable localhost HTTP/SSE stub.
// This proves client wiring, not database authorization or action atomicity.
import assert from "node:assert/strict";
import fs from "node:fs/promises";
import http from "node:http";
import path from "node:path";
import { randomUUID } from "node:crypto";
import { chromium } from "playwright-core";

const output = path.resolve(process.argv[2] ?? ".local/phase01/live-client");
await fs.mkdir(output, { recursive: true });
const report = {
  provenance:
    "real live client; synthetic localhost HTTP/SSE; no backend security or live services",
  checks: [],
  requests: [],
  replayCursors: [],
  errors: [],
};
const scenarios = JSON.parse(
  await fs.readFile("fixtures/customers.json", "utf8"),
).map(({ facts, ...x }) => x);
const sources = JSON.parse(
  await fs.readFile("apps/web/src/fixtures/public-demo.json", "utf8"),
).sources;
const runs = new Map();
const timers = new Set();
const sessions = new Map();
let current;
let submittedProposal;
let cancellations = [];
const makeSession = () => ({
  id: randomUUID(),
  scenario: scenarios[0],
  mode: "chat",
  version: 1,
  generation: 0,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
  expires_at: new Date(Date.now() + 86400000).toISOString(),
  verified: false,
  proposal: null,
  actions: [],
  messages: [],
  last_run: null,
});
function reset() {
  for (const timer of timers) clearInterval(timer);
  timers.clear();
  runs.clear();
  sessions.clear();
  current = makeSession();
  sessions.set(current.id, current);
  submittedProposal = null;
  cancellations = [];
}
const message = (role, text, run = null) => ({
  id: randomUUID(),
  role,
  text,
  mode: "chat",
  status: "completed",
  created_at: new Date().toISOString(),
  run_id: run?.id ?? null,
  citations: [],
});
function newRun(question, retry) {
  current.version++;
  const turn = retry
    ? current.messages.findLast((m) => m.role === "user")
    : message("user", question);
  if (!retry) current.messages.push(turn);
  const run = {
    id: randomUUID(),
    session_id: current.id,
    turn_id: turn.id,
    version: current.version,
    generation: 0,
    status: "running",
    created_at: new Date().toISOString(),
    completed_at: null,
    model: "synthetic-client-test",
    output_text: "",
    error_code: null,
    error_detail: null,
    provider_ttft_ms: null,
    release_ms: null,
    total_ms: null,
    input_tokens: null,
    output_tokens: null,
    total_tokens: null,
    paid_estimate_usd: null,
    usage_source: "unavailable",
    finish_reason: null,
    response_kind: "model",
    voice_metrics: {},
    grounding: {},
    frames: [],
    readers: new Set(),
  };
  runs.set(run.id, run);
  current.last_run = run;
  return run;
}
function event(run, type, payload) {
  const value = {
    schemaVersion: 1,
    sessionId: run.session_id,
    runId: run.id,
    turnId: run.turn_id,
    sequence: run.frames.length + 1,
    timestamp: new Date().toISOString(),
    type,
    payload,
  };
  run.frames.push(value);
  for (const reader of run.readers)
    reader.write(`id: ${value.sequence}\ndata: ${JSON.stringify(value)}\n\n`);
}
function finish(run, status = "completed") {
  run.status = status;
  run.completed_at = new Date().toISOString();
  const saved = message(
    "assistant",
    run.output_text || "Synthetic provider timed out. Retry is available.",
    run,
  );
  if (status === "cancelled") saved.status = "interrupted";
  current.messages.push(saved);
  event(run, `run.${status}`, {
    detail: status === "failed" ? "Synthetic provider timeout." : null,
  });
  for (const reader of run.readers) reader.end();
  run.readers.clear();
}
function stream(response, run, after = 0, disconnect = false) {
  response.writeHead(200, {
    "Content-Type": "text/event-stream",
    "Cache-Control": "no-cache",
    "X-Run-Id": run.id,
  });
  response.flushHeaders();
  // Replay includes one duplicate to verify client cursor deduplication.
  for (const frame of run.frames.filter(
    (x) => x.sequence >= Math.max(1, after),
  ))
    response.write(`data: ${JSON.stringify(frame)}\n\n`);
  if (run.status !== "running") return response.end();
  run.readers.add(response);
  response.on("close", () => run.readers.delete(response));
  if (disconnect)
    setTimeout(() => {
      run.readers.delete(response);
      response.end();
    }, 160);
}
function generate(run, question, retry) {
  event(run, "run.started", { detail: null });
  const fail = question.includes("timeout") && !retry;
  let i = 0;
  const count = question.includes("slow") ? 60 : 14;
  const timer = setInterval(() => {
    if (run.status !== "running") {
      clearInterval(timer);
      timers.delete(timer);
      return;
    }
    if (fail) {
      run.error_code = "timeout";
      run.error_detail = "Synthetic provider timeout.";
      finish(run, "failed");
      clearInterval(timer);
      timers.delete(timer);
      return;
    }
    const text = `Measured client stream segment ${++i}. `;
    run.output_text += text;
    event(run, "answer.delta", { text, source_ids: [] });
    if (i === count) {
      event(run, "answer.completed", { text: run.output_text, source_ids: [] });
      finish(run);
      clearInterval(timer);
      timers.delete(timer);
    }
  }, 70);
  timers.add(timer);
}
const serializable = (value) =>
  JSON.stringify(value, (key, item) =>
    key === "readers" || key === "frames" ? undefined : item,
  );
const types = {
  ".html": "text/html",
  ".js": "application/javascript",
  ".css": "text/css",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
};
const server = http.createServer(async (request, response) => {
  const url = new URL(request.url, "http://localhost");
  const json = (data, status = 200) => {
    response.writeHead(status, { "Content-Type": "application/json" });
    response.end(serializable(data));
  };
  try {
    if (!url.pathname.startsWith("/api/")) {
      const file = path.resolve(
        "apps/web/dist",
        url.pathname === "/" ? "index.html" : url.pathname.slice(1),
      );
      if (!file.startsWith(path.resolve("apps/web/dist") + path.sep))
        return json({}, 404);
      const data = await fs.readFile(file);
      response.writeHead(200, {
        "Content-Type": types[path.extname(file)] ?? "application/octet-stream",
      });
      return response.end(data);
    }
    report.requests.push(`${request.method} ${url.pathname}`);
    let body = {};
    if (request.method === "POST") {
      const parts = [];
      for await (const part of request) parts.push(part);
      body = JSON.parse(Buffer.concat(parts).toString());
      assert.equal(request.headers["x-supportloop-client"], "web");
    }
    if (url.pathname === "/api/scenarios") return json(scenarios);
    if (url.pathname === "/api/capabilities")
      return json({
        persistence: true,
        assistant: true,
        voice: false,
        failure_controls: false,
      });
    if (url.pathname === "/api/sessions") return json(current, 201);
    if (url.pathname.startsWith("/api/sources/"))
      return json(sources.find((s) => s.id === url.pathname.split("/").at(-1)));
    const sessionMatch = url.pathname.match(
      /^\/api\/sessions\/([^/]+)(?:\/(.+))?$/,
    );
    if (sessionMatch) {
      const session = sessions.get(sessionMatch[1]);
      if (!session) return json({ detail: "Session unavailable." }, 404);
      const action = sessionMatch[2];
      if (!action) return json(session);
      if (action === "mode") {
        current.mode = body.mode;
        current.version++;
        return json(current);
      }
      if (action === "traces")
        return json({
          session_version: current.version,
          saved_messages: current.messages.length,
          dispatch_budget: {},
          tool_events: [],
        });
      if (action === "challenge") {
        current.version++;
        return json({
          id: "00000000-0000-4000-8000-000000000003",
          code: "111111",
          expires_at: new Date(Date.now() + 300000).toISOString(),
          session: current,
        });
      }
      if (action === "verify") {
        assert.equal(body.code, "111111");
        current.verified = true;
        current.version++;
        return json(current);
      }
      if (action === "confirm") {
        submittedProposal = body.proposal;
        assert.deepEqual(body.proposal, current.proposal);
        assert.equal(body.expected_version, current.version);
        const run = newRun("", true);
        current.proposal = null;
        current.actions = [
          {
            id: "synthetic-client-receipt",
            kind: "refund",
            invoice: "I01",
            simulated: true,
          },
        ];
        run.output_text = "One synthetic client-test receipt displayed.";
        finish(run);
        return stream(response, run);
      }
      if (action === "runs") {
        assert.equal(body.expected_version, current.version);
        const run = newRun(body.text, false);
        generate(run, body.text, false);
        return stream(response, run, 0, body.text.includes("disconnect"));
      }
      throw new Error(`Unexpected session action ${action}`);
    }
    const runMatch = url.pathname.match(/^\/api\/runs\/([^/]+)(?:\/(.+))?$/);
    if (runMatch) {
      const run = runs.get(runMatch[1]);
      if (!run) return json({}, 404);
      if (!runMatch[2]) return json(run);
      if (runMatch[2] === "events") {
        const after = Number(url.searchParams.get("after"));
        report.replayCursors.push(after);
        return stream(response, run, after);
      }
      if (runMatch[2] === "cancel") {
        cancellations.push(run.id);
        finish(run, "cancelled");
        return json(run);
      }
      if (runMatch[2] === "retry") {
        const question = current.messages.findLast(
          (x) => x.role === "user",
        ).text;
        const next = newRun(question, true);
        generate(next, question, true);
        return stream(response, next);
      }
    }
    throw new Error(`Unexpected route ${request.method} ${url.pathname}`);
  } catch (error) {
    report.errors.push(String(error));
    if (!response.headersSent)
      json({ detail: "Synthetic harness failure." }, 500);
    else response.end();
  }
});
reset();
await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
const origin = `http://127.0.0.1:${server.address().port}`;
const browser = await chromium.launch({
  executablePath:
    process.env.BASELINE_CHROME ??
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  headless: true,
});
try {
  const context = await browser.newContext({
    viewport: { width: 1440, height: 1000 },
    reducedMotion: "reduce",
  });
  await context.route("**/*", (route) =>
    new URL(route.request().url()).origin === origin
      ? route.continue()
      : route.abort(),
  );
  const page = await context.newPage();
  page.on("pageerror", (e) => report.errors.push(e.message));
  const check = (name, result) => {
    assert.ok(result, name);
    report.checks.push(name);
  };
  async function boot() {
    await page.goto(origin + "/?mode=live");
    await page.waitForFunction(() => !document.querySelector(".loading-state"));
  }
  async function send(text) {
    await page.locator("#message").fill(text);
    await page.locator("#message").press("Enter");
  }
  async function idle() {
    await page.waitForFunction(
      () =>
        !document.querySelector('[aria-label="Live assistant answer"]') &&
        !document.querySelector(".composer textarea[readonly]"),
    );
  }
  await boot();
  await send("Please disconnect this synthetic stream");
  await idle();
  check(
    "SSE reconnect uses a positive cursor",
    report.replayCursors.some((x) => x > 0),
  );
  check(
    "Replay deduplicates events and preserves one question",
    current.messages.filter((x) => x.role === "user").length === 1 &&
      current.messages.filter((x) => x.role === "assistant").length === 1,
  );
  check(
    "Streaming completion retains keyboard focus",
    await page
      .locator("#message")
      .evaluate((el) => el === document.activeElement),
  );
  reset();
  current.messages = Array.from({ length: 40 }, (_, i) =>
    message(
      i % 2 ? "assistant" : "user",
      `Earlier synthetic message ${i}. ` + "Historical content. ".repeat(8),
    ),
  );
  await page.evaluate(() => localStorage.removeItem("supportloop.session.v1"));
  await boot();
  await page.locator(".messages").evaluate((el) => {
    el.scrollTop = 0;
    el.dispatchEvent(new Event("scroll"));
  });
  await send("A slow synthetic response");
  await page.getByRole("button", { name: "Stop", exact: true }).waitFor();
  await page.waitForFunction(() =>
    document
      .querySelector('[aria-label="Live assistant answer"] p')
      ?.textContent?.includes("segment"),
  );
  check(
    "Streaming does not move a reader away from older messages",
    await page.locator(".messages").evaluate((el) => el.scrollTop < 10),
  );
  await page.getByRole("button", { name: "Jump to latest" }).click();
  check(
    "Jump to latest restores following",
    await page
      .locator(".messages")
      .evaluate((el) => el.scrollHeight - el.scrollTop - el.clientHeight < 70),
  );
  const stoppedRun = current.last_run.id;
  await page.getByRole("button", { name: "Stop", exact: true }).click();
  await idle();
  check(
    "Stop targets the exact run and saves interrupted output",
    cancellations.includes(stoppedRun) &&
      current.last_run.status === "cancelled" &&
      current.messages.at(-1).status === "interrupted",
  );
  reset();
  await page.evaluate(() => localStorage.removeItem("supportloop.session.v1"));
  await boot();
  await send("A synthetic timeout");
  await page
    .getByRole("button", { name: "Retry answer", exact: true })
    .waitFor();
  await page.getByRole("button", { name: "Retry answer", exact: true }).click();
  await idle();
  check(
    "Retry reuses the existing question",
    current.messages.filter((m) => m.role === "user").length === 1 &&
      current.last_run.status === "completed",
  );
  reset();
  current.messages = [message("user", "Please refund my cancelled invoice")];
  const verification = newRun("", true);
  verification.status = "completed";
  verification.finish_reason = "VERIFY_REQUIRED";
  verification.output_text = "Verify your fictional identity to continue.";
  current.messages.push(
    message("assistant", verification.output_text, verification),
  );
  await page.evaluate(() => localStorage.removeItem("supportloop.session.v1"));
  await boot();
  await page
    .getByRole("button", { name: "Open demo verification card" })
    .click();
  await page.getByRole("textbox", { name: "Enter demo code" }).fill("111111");
  await page
    .getByRole("button", { name: "Verify demo identity", exact: true })
    .click();
  await page.getByRole("button", { name: "Continue account check" }).waitFor();
  check(
    "Dedicated verification field updates trusted session response",
    current.verified,
  );
  await page.getByRole("button", { name: "Continue account check" }).click();
  await idle();
  current.proposal = {
    id: randomUUID(),
    customer: "Mira Vale",
    invoice: "I01",
    amount_cents: 2900,
    currency: "USD",
    action: "refund",
    expires_at: new Date(Date.now() + 300000).toISOString(),
    version: 1,
    generation: 0,
  };
  const expected = structuredClone(current.proposal);
  await page.reload();
  await page
    .getByRole("button", { name: "Confirm simulated refund", exact: true })
    .waitFor();
  await page.setViewportSize({ width: 375, height: 844 });
  await page.evaluate(
    () =>
      new Promise((resolve) =>
        requestAnimationFrame(() => requestAnimationFrame(resolve)),
      ),
  );
  await page.evaluate(() => {
    const label = document.createElement("div");
    label.textContent = "SYNTHETIC TRANSPORT · CLIENT TEST ONLY";
    label.style.cssText =
      "position:fixed;bottom:0;left:0;z-index:999;background:#172033;color:white;padding:3px 7px;font:10px system-ui;pointer-events:none";
    document.body.append(label);
  });
  await page.screenshot({
    path: path.join(output, "live-confirmation-375.png"),
    fullPage: true,
    animations: "disabled",
  });
  await page
    .getByRole("button", { name: "Confirm simulated refund", exact: true })
    .click();
  await idle();
  check(
    "Confirmation sends the exact unformatted server proposal",
    JSON.stringify(submittedProposal) === JSON.stringify(expected),
  );
  check(
    "Receipt is displayed from the server response",
    (await page.locator(".action-receipt").innerText()).includes(
      "synthetic-client-receipt",
    ),
  );
  await page.getByRole("button", { name: "Voice", exact: true }).click();
  await page.locator(".voice-panel h2").waitFor();
  assert.equal(
    await page.locator(".voice-panel h2").innerText(),
    "Microphone off",
  );
  check(
    "Mode switch preserves saved context and exposes unavailable voice",
    current.mode === "voice" &&
      current.actions.length === 1 &&
      (await page
        .getByRole("button", { name: "Start microphone" })
        .isDisabled()),
  );
  await page.getByRole("button", { name: "Chat", exact: true }).click();
  await page.locator("#message").waitFor();
  const alternate = makeSession();
  alternate.scenario = scenarios[1];
  sessions.set(alternate.id, alternate);
  const missing = {
    id: randomUUID(),
    title: "Unavailable example",
    customer: "Synthetic",
    expires: new Date(Date.now() + 60000).toISOString(),
    updated: new Date().toISOString(),
  };
  await page.evaluate(
    ({ entry, missing }) =>
      localStorage.setItem(
        "supportloop.history.v1",
        JSON.stringify([entry, missing]),
      ),
    {
      entry: {
        id: alternate.id,
        title: alternate.scenario.title,
        customer: alternate.scenario.name,
        expires: alternate.expires_at,
        updated: alternate.updated_at,
      },
      missing,
    },
  );
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.reload();
  await page.waitForFunction(() => !document.querySelector(".loading-state"));
  await page
    .locator(".history-item")
    .filter({ hasText: alternate.scenario.title })
    .click();
  await page.waitForFunction(
    (name) => document.querySelector(".customer-card h2")?.textContent === name,
    alternate.scenario.name,
  );
  check(
    "Live history reopens through an actual scoped API read",
    report.requests.includes(`GET /api/sessions/${alternate.id}`),
  );
  await page
    .locator(".history-item")
    .filter({ hasText: "Unavailable example" })
    .click();
  await page.getByRole("alert").waitFor();
  check(
    "Rejected history entry is removed; stored IDs grant no client access",
    (await page
      .locator(".history-item")
      .filter({ hasText: "Unavailable example" })
      .count()) === 0 &&
      (await page.getByRole("alert").innerText()).includes("unavailable"),
  );
  await page.getByRole("button", { name: "Knowledge", exact: true }).click();
  sources.find((x) => x.id === "BILL-1").title =
    "LongUnbrokenSourceTitle".repeat(7);
  await page
    .getByRole("dialog", { name: "Public support guides" })
    .getByRole("button", { name: /Billing & refunds/ })
    .click();
  await page.getByRole("dialog", { name: "Source evidence" }).waitFor();
  await page.setViewportSize({ width: 375, height: 844 });
  check(
    "Long citation title wraps inside the mobile drawer",
    await page
      .locator(".drawer")
      .evaluate((el) => el.scrollWidth <= el.clientWidth),
  );
  check(
    "Client request headers and local harness stayed valid",
    report.errors.length === 0,
  );
  await context.close();
} catch (error) {
  report.failure = String(error.stack ?? error);
  throw error;
} finally {
  for (const timer of timers) clearInterval(timer);
  await browser.close();
  server.closeAllConnections();
  await new Promise((resolve) => server.close(resolve));
  await fs.writeFile(
    path.join(output, "verification.json"),
    JSON.stringify(report, null, 2) + "\n",
  );
}
console.log(
  `${report.checks.length} live-client assertions passed using synthetic localhost transport.`,
);
