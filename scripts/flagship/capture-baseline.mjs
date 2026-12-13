// Read-only synthetic UI capture. No API, database, provider or microphone access.
// Build first; run: node scripts/flagship/capture-baseline.mjs [output-directory]
import assert from "node:assert/strict";
import fs from "node:fs/promises";
import path from "node:path";
import { chromium } from "playwright-core";

const root = process.cwd();
const output = path.resolve(process.argv[2] ?? ".local/flagship-baseline");
await fs.mkdir(output, { recursive: true });
const customers = JSON.parse(
  await fs.readFile("fixtures/customers.json", "utf8"),
);
const policies = JSON.parse(
  await fs.readFile("knowledge/policies.json", "utf8"),
);
const scenarios = customers.map(({ facts, ...scenario }) => scenario);
const source = policies.find((row) => row.id === "BILL-5");
const id = "00000000-0000-4000-8000-000000000001";
const citation = { ...source, checksum: "synthetic-ui-capture-only" };
delete citation.topic;
delete citation.tier;
delete citation.keywords;
delete citation.precedence;
const base = {
  id,
  scenario: scenarios[0],
  mode: "chat",
  version: 1,
  generation: 0,
  created_at: "2026-12-09T18:00:00Z",
  updated_at: "2026-12-09T18:00:00Z",
  expires_at: "2026-12-10T18:00:00Z",
  verified: false,
  proposal: null,
  actions: [],
  messages: [],
  last_run: null,
};
const messages = [
  {
    id: "ui-user",
    role: "user",
    text: "How long do I have to ask for a refund?",
    citations: [],
  },
  {
    id: "ui-answer",
    role: "assistant",
    text: source.text,
    citations: [citation],
  },
].map((item) => ({
  ...item,
  mode: "chat",
  status: "completed",
  created_at: base.created_at,
  run_id: null,
}));
const proposal = {
  id: "00000000-0000-4000-8000-000000000002",
  customer: scenarios[0].name,
  invoice: "I01",
  amount_cents: 2900,
  currency: "USD",
  action: "refund",
  expires_at: "2026-12-09T18:05:00Z",
  version: 1,
  generation: 0,
};
const browser = await chromium.launch({
  executablePath:
    process.env.BASELINE_CHROME ??
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  headless: true,
});
const report = {
  provenance:
    "synthetic UI responses; actual built React UI; no backend validation",
  browser: browser.version(),
  captures: [],
  assertions: [],
  unexpected: [],
};
let state = structuredClone(base);
let outage = false;
const types = {
  ".html": "text/html",
  ".js": "application/javascript",
  ".css": "text/css",
  ".woff2": "font/woff2",
  ".woff": "font/woff",
};
try {
  const context = await browser.newContext({
    reducedMotion: "reduce",
    timezoneId: "America/Chicago",
  });
  await context.route("**/*", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const json = (body, status = 200) =>
      route.fulfill({
        status,
        contentType: "application/json",
        body: JSON.stringify(body),
      });
    if (url.origin !== "https://supportloop.invalid") {
      report.unexpected.push(request.url());
      return route.abort();
    }
    if (url.pathname.startsWith("/api/")) {
      if (outage)
        return json(
          { detail: "Synthetic baseline: session storage unavailable." },
          503,
        );
      if (url.pathname === "/api/scenarios") return json(scenarios);
      if (url.pathname === "/api/capabilities")
        return json({
          persistence: true,
          assistant: false,
          failure_controls: false,
          voice: false,
          speech_engine: null,
        });
      if (url.pathname === "/api/sessions" && request.method() === "POST")
        return json(state, 201);
      if (url.pathname === `/api/sessions/${id}`) return json(state);
      if (url.pathname === `/api/sessions/${id}/traces`)
        return json({
          session_version: state.version,
          saved_messages: state.messages.length,
          dispatch_budget: {},
          tool_events: [],
          retention_enabled: false,
        });
      if (url.pathname.startsWith("/api/sources/")) return json(source);
      report.unexpected.push(`${request.method()} ${url.pathname}`);
      return json(
        { detail: "Not implemented by read-only capture harness." },
        501,
      );
    }
    const relative =
      url.pathname === "/" ? "index.html" : url.pathname.slice(1);
    const file = path.resolve(root, "apps/web/dist", relative);
    assert.ok(file.startsWith(path.join(root, "apps/web/dist") + path.sep));
    try {
      return route.fulfill({
        body: await fs.readFile(file),
        contentType: types[path.extname(file)] ?? "application/octet-stream",
      });
    } catch {
      return route.fulfill({ status: 404, body: "Missing build asset" });
    }
  });
  const page = await context.newPage();
  page.on("pageerror", (error) => report.unexpected.push(error.message));
  async function load(width, name, next = base, failed = false) {
    state = structuredClone(next);
    outage = failed;
    await page.setViewportSize({ width, height: width < 768 ? 844 : 1000 });
    await page.goto("https://supportloop.invalid/");
    await page.waitForFunction(() => !document.querySelector(".loading-state"));
    await page.evaluate(() => {
      const label = document.createElement("div");
      label.textContent = "SYNTHETIC UI BASELINE · NO BACKEND";
      label.style.cssText =
        "position:fixed;bottom:0;left:0;z-index:99999;background:#172033;color:white;padding:4px 8px;font:11px system-ui;pointer-events:none";
      document.body.append(label);
    });
    return { width, name };
  }
  async function capture(meta) {
    await page.screenshot({
      path: path.join(output, `${meta.name}.png`),
      fullPage: true,
      animations: "disabled",
    });
    report.captures.push({
      ...meta,
      ...(await page.evaluate(() => ({
        viewport: innerWidth,
        documentWidth: document.documentElement.scrollWidth,
        horizontalOverflow: document.documentElement.scrollWidth > innerWidth,
      }))),
    });
  }
  for (const width of [375, 768, 1024, 1440]) {
    await capture(await load(width, `empty-${width}`));
    await capture(await load(width, `cited-${width}`, { ...base, messages }));
  }
  await load(1440, "keyboard");
  const help = page.getByRole("button", { name: "About this demo" });
  await help.focus();
  await page.keyboard.press("Enter");
  await page.getByRole("dialog").waitFor();
  await page.keyboard.press("Escape");
  assert.equal(
    await help.evaluate((el) => el === document.activeElement),
    true,
  );
  report.assertions.push("Keyboard opens help; Escape restores opener focus");
  await capture(
    await load(375, "proposal-375", {
      ...base,
      verified: true,
      messages,
      proposal,
    }),
  );
  assert.equal(
    await page
      .getByRole("button", { name: "Confirm simulated refund" })
      .count(),
    1,
  );
  report.assertions.push("Exact simulated confirmation visible; never clicked");
  await load(375, "source-375", { ...base, messages });
  await page.getByRole("button", { name: /BILL-5/ }).click();
  await page.getByRole("dialog").waitFor();
  await capture({ width: 375, name: "source-375" });
  await load(1440, "inspect-1440", { ...base, messages });
  await page.getByRole("button", { name: "Inspect", exact: true }).click();
  await page.getByRole("region", { name: "Session diagnostics" }).waitFor();
  await capture({ width: 1440, name: "inspect-1440" });
  await capture(
    await load(375, "voice-unavailable-375", { ...base, mode: "voice" }),
  );
  await capture(await load(375, "storage-unavailable-375", base, true));
  assert.deepEqual(report.unexpected, []);
  await context.close();
} finally {
  await browser.close();
  await fs.writeFile(
    path.join(output, "browser.json"),
    JSON.stringify(report, null, 2) + "\n",
  );
}
console.log(JSON.stringify(report, null, 2));
