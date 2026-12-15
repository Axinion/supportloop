// One-page real local HTTP/UI regression after the framework update.
import assert from "node:assert/strict";
import fs from "node:fs/promises";
import path from "node:path";
import { chromium } from "playwright-core";
const origin = process.env.TEST_BASE_URL;
assert.ok(
  origin &&
    new URL(origin).hostname === "127.0.0.1" &&
    new URL(origin).port === "48241",
  "Use the isolated local-check.py port 48241",
);
assert.equal(process.env.GEMINI_API_KEY, "");
const out = path.resolve(process.argv[2] ?? ".local/phase09-hardening/browser");
await fs.mkdir(out, { recursive: true });
const report = {
  provenance:
    "actual built UI + updated local FastAPI/Starlette + disposable DB; provider disabled",
  checks: [],
  screenshots: [],
  errors: [],
  external: [],
};
function check(name, value = true) {
  assert.ok(value, name);
  report.checks.push(name);
}
let browser;
try {
  browser = await chromium.launch({
    executablePath:
      process.env.BASELINE_CHROME ??
      "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    headless: true,
    args: ["--renderer-process-limit=1", "--disable-background-networking"],
  });
  const context = await browser.newContext({
    viewport: { width: 1440, height: 1000 },
    reducedMotion: "reduce",
  });
  await context.route("**/*", (route) => {
    if (new URL(route.request().url()).origin !== origin) {
      report.external.push(route.request().url());
      return route.abort();
    }
    return route.continue();
  });
  const page = await context.newPage();
  page.setDefaultTimeout(7000);
  page.on("pageerror", (e) => report.errors.push(e.message));
  await page.goto(origin);
  await page
    .getByRole("button", { name: "Request human handoff", exact: true })
    .waitFor();
  check("Updated API creates an owned session and loads customer UI");
  await page
    .getByRole("button", { name: "Request human handoff", exact: true })
    .click();
  await page
    .getByLabel("What still needs attention?")
    .fill("Synthetic security-update handoff; no account action requested.");
  await page
    .getByRole("button", { name: "Create support case", exact: true })
    .click();
  await page.getByRole("button", { name: "Track case", exact: true }).waitFor();
  check("Customer handoff persists with current JSON/cookie contracts");
  await page
    .getByRole("button", { name: "Open agent sandbox", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Enter simulated agent role", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Take over conversation", exact: true })
    .waitFor();
  await page.getByRole("button", { name: "Assign to me", exact: true }).click();
  await page
    .getByRole("button", { name: "Assign to me", exact: true })
    .waitFor({ state: "detached" });
  await page
    .getByRole("button", { name: "Take over conversation", exact: true })
    .click();
  await page.getByText("Demo agent owns replies", { exact: true }).waitFor();
  check("Server-authorized role, assignment and takeover remain functional");
  await page
    .getByLabel("Private internal note")
    .fill("SYNTHETIC-HARDENING-INTERNAL-NOTE");
  await page
    .getByRole("button", { name: "Save internal note", exact: true })
    .click();
  await page
    .locator(".internal-note")
    .getByText("SYNTHETIC-HARDENING-INTERNAL-NOTE", { exact: true })
    .waitFor();
  await page
    .getByLabel(/Reply as Demo agent/)
    .fill(
      "Synthetic human response after dependency remediation; no refund executed.",
    );
  await page
    .getByRole("button", { name: "Approve & send", exact: true })
    .click();
  await page
    .locator(".message-meta")
    .getByText("Demo agent", { exact: true })
    .waitFor();
  check("Reviewed human reply persists once");
  await page.screenshot({
    path: path.join(out, "agent-updated-framework.png"),
  });
  report.screenshots.push("agent-updated-framework.png");
  await page.goto(origin);
  await page.getByText("Simulated human", { exact: true }).waitFor();
  check(
    "Customer sees labeled human response",
    await page
      .getByText(
        "Synthetic human response after dependency remediation; no refund executed.",
        { exact: true },
      )
      .isVisible(),
  );
  check(
    "Customer cannot see the private note",
    !(await page.locator("body").innerText()).includes(
      "SYNTHETIC-HARDENING-INTERNAL-NOTE",
    ),
  );
  check(
    "Voice remains disabled during human takeover",
    await page.getByRole("button", { name: "Voice", exact: true }).isDisabled(),
  );
  const headers = await page.evaluate(async () => {
    const r = await fetch("/", { headers: { Range: "bytes=0-9" } });
    return {
      status: r.status,
      csp: r.headers.get("Content-Security-Policy"),
      range: r.headers.get("Content-Range"),
      length: (await r.arrayBuffer()).byteLength,
    };
  });
  check(
    "Real updated FileResponse supports bounded ranges and keeps CSP",
    headers.status === 206 &&
      headers.length === 10 &&
      headers.range.startsWith("bytes 0-9/") &&
      headers.csp.includes("frame-ancestors 'none'"),
  );
  await page.setViewportSize({ width: 375, height: 812 });
  check(
    "Updated real customer UI has no mobile overflow",
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  await page.screenshot({
    path: path.join(out, "customer-updated-framework-mobile.png"),
  });
  report.screenshots.push("customer-updated-framework-mobile.png");
  check(
    "No browser exceptions or external/provider requests",
    report.errors.length === 0 && report.external.length === 0,
  );
  await context.close();
} finally {
  if (browser) await browser.close();
  await fs.writeFile(
    path.join(out, "report.json"),
    JSON.stringify(report, null, 2) + "\n",
  );
}
console.log(
  `PASS: ${report.checks.length} real local updated-framework browser assertions; ${report.screenshots.length} screenshots; one page/context.`,
);
