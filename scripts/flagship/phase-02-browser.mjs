// Actual built UI + FastAPI + disposable TLS PostgreSQL. No provider credentials.
import assert from "node:assert/strict";
import fs from "node:fs/promises";
import path from "node:path";
import { chromium } from "playwright-core";
const origin = "http://127.0.0.1:48240";
const output = path.resolve(process.argv[2] ?? ".local/phase02/browser");
await fs.mkdir(output, { recursive: true });
const report = {
  provenance:
    "real built UI / local FastAPI / isolated PostgreSQL; fictional support; provider disabled; not model quality",
  checks: [],
  screenshots: [],
  errors: [],
  network: [],
};
const check = (name, condition = true) => {
  assert.ok(condition, name);
  report.checks.push(name);
};
const browser = await chromium.launch({
  executablePath:
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  headless: true,
});
const context = await browser.newContext({
  viewport: { width: 1440, height: 1000 },
  reducedMotion: "reduce",
  timezoneId: "America/Chicago",
});
await context.route("**/*", (route) =>
  new URL(route.request().url()).origin === origin
    ? route.continue()
    : route.abort(),
);
const page = await context.newPage();
const capture = async (page, name) => {
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: path.join(output, `${name}.png`) });
  report.screenshots.push(`${name}.png`);
};
function watch(page) {
  page.on("pageerror", (e) => report.errors.push(e.message));
  page.on("request", (r) => {
    if (new URL(r.url()).pathname.startsWith("/api/"))
      report.network.push({
        method: r.method(),
        path: new URL(r.url()).pathname,
      });
  });
}
watch(page);
async function request(page, url, body) {
  return page.evaluate(
    async ({ url, body }) => {
      const response = await fetch(url, {
        method: body === undefined ? "GET" : "POST",
        headers: {
          "X-SupportLoop-Client": "web",
          "Content-Type": "application/json",
        },
        body: body === undefined ? undefined : JSON.stringify(body),
      });
      return { status: response.status, body: await response.json() };
    },
    { url, body },
  );
}
try {
  await page.goto(origin);
  await page
    .getByRole("button", { name: "Request human handoff", exact: true })
    .waitFor();
  const id = await page.evaluate(() =>
    localStorage.getItem("supportloop.session.v1"),
  );
  const agentPath = `/?mode=live&workspace=agent&session=${id}`;
  const denied = await context.newPage();
  watch(denied);
  await denied.goto(origin + agentPath);
  await denied
    .getByText("Open the simulated agent sandbox for this session first.")
    .waitFor();
  check("Workspace URL alone cannot grant agent access");
  await denied.close();
  await page
    .getByRole("button", { name: "Request human handoff", exact: true })
    .click();
  await page
    .getByLabel("What still needs attention?")
    .fill(
      "Please review my disputed fictional refund and explain the missing documentation.",
    );
  await page
    .getByRole("button", { name: "Create support case", exact: true })
    .click();
  await page.getByRole("button", { name: "Track case", exact: true }).waitFor();
  check(
    "New case restores focus to Track case",
    await page
      .getByRole("button", { name: "Track case", exact: true })
      .evaluate((el) => el === document.activeElement),
  );
  let s = (await request(page, `/api/sessions/${id}`)).body;
  check(
    "Customer request creates a queued structured handoff",
    s.ticket.status === "queued" &&
      s.ticket.handoff.provenance === "synthetic_demo",
  );
  await capture(page, "customer-case-1440-light");
  await page
    .getByRole("button", { name: "Open agent sandbox", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Enter simulated agent role", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Take over conversation", exact: true })
    .waitFor();
  const agent = page;
  const customer = await context.newPage();
  watch(customer);
  await customer.goto(origin);
  await customer
    .getByRole("button", { name: "Track case", exact: true })
    .waitFor();
  await agent
    .getByRole("button", { name: "Assign to me", exact: true })
    .click();
  await agent
    .getByRole("button", { name: "Assign to me", exact: true })
    .waitFor({ state: "detached" });
  check("Agent assignment is persisted");
  await agent
    .getByRole("button", { name: "Take over conversation", exact: true })
    .click();
  await agent.getByText("Demo agent owns replies", { exact: true }).waitFor();
  check("Takeover pauses AI and enables the human composer");
  check(
    "Takeover moves keyboard focus to human reply",
    await agent
      .getByLabel(/Reply as Demo agent/)
      .evaluate((el) => el === document.activeElement),
  );
  await customer.reload();
  await customer
    .getByText(
      "Simulated human support · AI replies are paused. Messages go to the demo agent.",
      { exact: true },
    )
    .waitFor();
  check(
    "Customer sees explicit human control and disabled voice",
    await customer
      .getByRole("button", { name: "Voice", exact: true })
      .isDisabled(),
  );
  await customer
    .getByRole("textbox", { name: "Message", exact: true })
    .fill("My fictional cancellation reference is DEMO-CANCEL.");
  await customer
    .getByRole("button", { name: "Send message", exact: true })
    .click();
  await customer
    .getByText("My fictional cancellation reference is DEMO-CANCEL.", {
      exact: true,
    })
    .waitFor();
  check("Customer messages during takeover persist without starting an AI run");
  await agent.reload();
  await agent
    .getByLabel("Private internal note")
    .fill(
      "SYNTHETIC-AGENT-ONLY: review the fictional dispute before making claims.",
    );
  await agent
    .getByRole("button", { name: "Save internal note", exact: true })
    .click();
  await agent
    .locator(".internal-note")
    .getByText(/SYNTHETIC-AGENT-ONLY/)
    .waitFor();
  s = (await request(customer, `/api/sessions/${id}`)).body;
  const publicTicket = await request(customer, `/api/sessions/${id}/ticket`);
  const trace = await request(customer, `/api/sessions/${id}/traces`);
  check(
    "Internal note is absent from session, ticket and trace responses",
    ![s, publicTicket.body, trace.body].some((x) =>
      JSON.stringify(x).includes("SYNTHETIC-AGENT-ONLY"),
    ),
  );
  check(
    "Private note text is absent from browser storage",
    !(
      await agent.evaluate(() =>
        JSON.stringify([
          Object.entries(localStorage),
          Object.entries(sessionStorage),
        ]),
      )
    ).includes("SYNTHETIC-AGENT-ONLY"),
  );
  await agent
    .getByRole("button", { name: "Insert editable suggestion", exact: true })
    .click();
  await agent
    .getByLabel(/Reply as Demo agent/)
    .fill(
      "I reviewed the fictional dispute. The supplied documentation is incomplete, so no refund has been executed. Please clarify the cancellation date.",
    );
  check(
    "Suggested reply is editable and has not sent itself",
    !(await request(customer, `/api/sessions/${id}`)).body.messages.some(
      (x) => x.author_kind === "human",
    ),
  );
  // Lose one already-committed HTTP response. Retry must retain the exact UUID.
  let lost = false;
  await agent.route(
    "**/api/agent/sessions/*/tickets/*/commands",
    async (route) => {
      if (!lost && route.request().postDataJSON()?.action === "reply") {
        lost = true;
        await route.fetch();
        await route.abort("failed");
      } else await route.continue();
    },
  );
  await agent
    .getByRole("button", { name: "Approve & send", exact: true })
    .click();
  await agent
    .getByRole("button", { name: "Retry same operation", exact: true })
    .waitFor();
  check(
    "Lost response keeps a deliberate same-operation retry",
    lost &&
      (await agent
        .getByRole("button", { name: "Approve & send", exact: true })
        .isDisabled()),
  );
  await agent
    .getByRole("button", { name: "Retry same operation", exact: true })
    .click();
  await agent
    .locator(".message-meta")
    .getByText("Demo agent", { exact: true })
    .waitFor();
  s = (await request(customer, `/api/sessions/${id}`)).body;
  check(
    "Lost human-reply response replays once with no duplicate message",
    s.messages.filter((x) => x.author_kind === "human").length === 1,
  );
  await customer.reload();
  await customer.getByText("Simulated human", { exact: true }).waitFor();
  check("Customer-facing human reply is explicitly labeled");
  await agent.getByLabel("Priority", { exact: true }).selectOption("high");
  await agent
    .getByRole("button", { name: "Return to AI", exact: true })
    .click();
  await agent.getByText("AI owns replies", { exact: true }).waitFor();
  check("Return-to-AI changes control without dispatching a response");
  check(
    "Returning control restores focus to takeover",
    await agent
      .getByRole("button", { name: "Take over conversation", exact: true })
      .evaluate((el) => el === document.activeElement),
  );
  await agent
    .getByRole("button", { name: "Take over conversation", exact: true })
    .click();
  await agent
    .getByRole("button", { name: "Resolve case", exact: true })
    .click();
  await agent
    .getByLabel("Resolution outcome")
    .fill(
      "Explained the missing documentation and recorded the fictional dispute; no account action was taken.",
    );
  await agent
    .getByRole("button", { name: "Record resolution", exact: true })
    .click();
  await agent
    .getByRole("button", { name: "Reopen case", exact: true })
    .waitFor();
  check(
    "Resolution restores focus to Reopen case",
    await agent
      .getByRole("button", { name: "Reopen case", exact: true })
      .evaluate((el) => el === document.activeElement),
  );
  await agent.getByLabel("Show cases").selectOption("resolved");
  await agent.locator(".case-item").waitFor();
  check("Resolved queue filter reflects the saved resolution");
  await customer.reload();
  await customer
    .getByRole("button", { name: "Track case", exact: true })
    .click();
  await customer.getByRole("button", { name: "Helpful", exact: true }).click();
  await customer.getByText("Recorded: helpful.", { exact: false }).waitFor();
  await capture(customer, "customer-resolution");
  check("Customer tracks resolution and records feedback");
  await customer
    .getByRole("button", { name: "Reopen case", exact: true })
    .click();
  await customer
    .getByText("Customer case reopened for review.", { exact: true })
    .waitFor();
  check("Customer reopening appends public status history");
  await customer
    .getByRole("button", { name: "Close dialog", exact: true })
    .click();
  await agent.reload();
  await agent
    .getByRole("button", { name: "Take over conversation", exact: true })
    .click();
  await agent.getByText("Demo agent owns replies", { exact: true }).waitFor();
  for (const [width, height] of [
    [1440, 1000],
    [1024, 900],
    [768, 1024],
    [375, 812],
  ]) {
    await agent.setViewportSize({ width, height });
    if (width < 1100)
      await agent
        .getByRole("button", { name: "conversation", exact: true })
        .click();
    check(
      `No document overflow at ${width}px`,
      await agent.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
    check(
      `Human composer reachable at ${width}px`,
      await agent.getByLabel(/Reply as Demo agent/).isVisible(),
    );
    await capture(agent, `agent-${width}-light`);
    if (width < 1100) {
      await agent.getByRole("button", { name: "context", exact: true }).click();
      await agent.getByLabel("Private internal note").waitFor();
      check(`Stacked context works at ${width}px`);
      await capture(agent, `agent-${width}-context`);
      await agent.getByRole("button", { name: "queue", exact: true }).click();
      await agent.getByLabel("Show cases").waitFor();
      check(`Stacked queue works at ${width}px`);
    }
  }
  await agent.setViewportSize({ width: 1440, height: 1000 });
  await agent
    .getByRole("button", { name: "Appearance and workspace", exact: true })
    .click();
  await agent.getByRole("radio", { name: "dark", exact: true }).check();
  await agent
    .getByRole("button", { name: "Close dialog", exact: true })
    .click();
  await capture(agent, "agent-1440-dark");
  check(
    "Dark theme applies to agent panels",
    await agent.evaluate(
      () => document.documentElement.dataset.theme === "dark",
    ),
  );
  await agent
    .getByRole("button", { name: "Case history", exact: true })
    .click();
  await agent
    .getByRole("button", { name: "Close dialog", exact: true })
    .press("Escape");
  check(
    "History dialog Escape restores keyboard focus",
    await agent
      .getByRole("button", { name: "Case history", exact: true })
      .evaluate((el) => el === document.activeElement),
  );
  const outsider = await browser.newContext();
  const outsiderPage = await outsider.newPage();
  await outsiderPage.goto(origin + agentPath);
  check(
    "A different visitor cannot access this case",
    (await request(outsiderPage, `/api/agent/sessions/${id}`)).status === 404,
  );
  await outsider.close();
  const other = await request(agent, "/api/sessions", {
    scenario_id: "D02",
    request_id: crypto.randomUUID(),
  });
  check(
    "Agent capability does not authorize another owned session",
    (await request(agent, `/api/agent/sessions/${other.body.id}`)).status ===
      403,
  );
  check(
    "No AI run endpoint was requested by the handoff journey",
    !report.network.some((x) => x.path.endsWith("/runs")),
  );
  check("No browser exceptions", report.errors.length === 0);
} finally {
  await fs.writeFile(
    path.join(output, "report.json"),
    JSON.stringify(report, null, 2) + "\n",
  );
  await browser.close();
}
console.log(
  `PASS: ${report.checks.length} real local browser assertions, ${report.screenshots.length} screenshots.`,
);
