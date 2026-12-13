// Actual built UI, offline fixtures. Abort external traffic; never use a live API.
import assert from "node:assert/strict";
import fs from "node:fs/promises";
import path from "node:path";
import { chromium } from "playwright-core";

const output = path.resolve(
  process.argv[2] ?? ".local/phase01/fixture-browser",
);
await fs.mkdir(output, { recursive: true });
const report = {
  provenance:
    "actual built UI; deterministic offline fixtures; no backend acceptance",
  checks: [],
  screenshots: [],
  contrast: [],
  requests: [],
  errors: [],
};
const browser = await chromium.launch({
  executablePath:
    process.env.BASELINE_CHROME ??
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  headless: true,
});
const origin = "https://supportloop.invalid";
const types = {
  ".html": "text/html",
  ".js": "application/javascript",
  ".css": "text/css",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
};
try {
  const context = await browser.newContext({
    reducedMotion: "reduce",
    timezoneId: "America/Chicago",
  });
  await context.route("**/*", async (route) => {
    const url = new URL(route.request().url());
    if (url.origin !== origin || url.pathname.startsWith("/api/")) {
      report.requests.push(url.href);
      return route.abort();
    }
    const file = path.resolve(
      "apps/web/dist",
      url.pathname === "/" ? "index.html" : url.pathname.slice(1),
    );
    assert.ok(file.startsWith(path.resolve("apps/web/dist") + path.sep));
    try {
      await route.fulfill({
        body: await fs.readFile(file),
        contentType: types[path.extname(file)] ?? "application/octet-stream",
      });
    } catch {
      await route.fulfill({ status: 404 });
    }
  });
  const page = await context.newPage();
  page.on("pageerror", (e) => report.errors.push(e.message));
  const check = (name, value) => {
    assert.ok(value, name);
    report.checks.push(name);
  };
  const close = async () => {
    await page.keyboard.press("Escape");
    await page.waitForFunction(() => !document.querySelector("dialog[open]"));
  };
  async function capture(name) {
    const dimensions = await page.evaluate(() => ({
      viewport: innerWidth,
      document: document.documentElement.scrollWidth,
      transcript: document.querySelector(".messages")?.clientHeight,
    }));
    check(
      `${name}: no horizontal overflow`,
      dimensions.document === dimensions.viewport,
    );
    check(`${name}: readable transcript region`, dimensions.transcript >= 100);
    await page.screenshot({
      path: path.join(output, `${name}.png`),
      animations: "disabled",
    });
    report.screenshots.push({ name, ...dimensions });
  }
  for (const theme of ["light", "dark"]) {
    for (const width of [375, 768, 1024, 1440]) {
      await page.setViewportSize({ width, height: width < 768 ? 844 : 1000 });
      await page.goto(origin + "/?mode=fixture");
      await page.evaluate(
        (value) => localStorage.setItem("supportloop.theme.v1", value),
        theme,
      );
      await page.reload();
      await page
        .getByRole("heading", { name: "Let’s get it resolved." })
        .waitFor();
      check(
        `${theme}-${width}: selected theme applied`,
        (await page.getAttribute("html", "data-theme")) === theme,
      );
      await capture(`${theme}-${width}`);
      if (width === 375) {
        const ratios = await page.evaluate(() => {
          const css = getComputedStyle(document.documentElement);
          const luminance = (hex) => {
            let value = hex.trim().replace("#", "");
            if (value.length === 3)
              value = [...value].map((x) => x + x).join("");
            const rgb = value.match(/.{2}/g).map((x) => parseInt(x, 16) / 255);
            return rgb
              .map((x) =>
                x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4,
              )
              .reduce((sum, x, i) => sum + x * [0.2126, 0.7152, 0.0722][i], 0);
          };
          const pairs = [
            ...["--text", "--secondary", "--muted"].flatMap((foreground) =>
              ["--surface", "--bg", "--surface-subtle"].map((background) => [
                foreground,
                background,
              ]),
            ),
            ["--accent-text", "--accent-soft"],
            ["--success", "--success-soft"],
            ["--danger", "--danger-soft"],
            ["--warning", "--warning-soft"],
          ];
          return pairs.map(([foreground, background]) => {
            const [a, b] = [
              luminance(css.getPropertyValue(foreground)),
              luminance(css.getPropertyValue(background)),
            ].sort((a, b) => a - b);
            return { foreground, background, ratio: (b + 0.05) / (a + 0.05) };
          });
        });
        report.contrast.push({ theme, ratios });
        check(
          `${theme}: semantic text token pairs meet 4.5:1`,
          ratios.every((x) => x.ratio >= 4.5),
        );
      }
    }
  }
  await page.setViewportSize({ width: 1440, height: 1000 });
  const source = page
    .locator(".citation-list")
    .getByRole("button", { name: /Refund window BILL-5/ });
  await source.click();
  await page.getByRole("dialog", { name: "Source evidence" }).waitFor();
  check(
    "Source drawer shows version and fixture date",
    await page
      .getByRole("dialog")
      .innerText()
      .then(
        (text) =>
          text.includes("Version 1") && text.includes("November 28, 2026"),
      ),
  );
  await page.screenshot({
    path: path.join(output, "source-dark.png"),
    animations: "disabled",
  });
  await close();
  check(
    "Source drawer restores citation focus",
    await source.evaluate((el) => el === document.activeElement),
  );
  await source.focus();
  await page.keyboard.press("Enter");
  await page.getByRole("dialog", { name: "Source evidence" }).waitFor();
  await page.getByRole("button", { name: "Close dialog" }).focus();
  await page.keyboard.press("Tab");
  check(
    "Source modal wraps forward focus",
    await page
      .getByRole("button", { name: "Close dialog" })
      .evaluate((el) => el === document.activeElement),
  );
  await page.keyboard.press("Shift+Tab");
  check(
    "Source modal wraps backward focus",
    await page
      .getByRole("button", { name: "Close dialog" })
      .evaluate((el) => el === document.activeElement),
  );
  await close();
  await page.getByRole("button", { name: "View example outcome" }).click();
  check(
    "Read-only workflow has exact example amount and no confirmation",
    (await page.getByRole("dialog").innerText()).includes("USD 29.00") &&
      (await page
        .getByRole("button", { name: "Confirm simulated refund" })
        .count()) === 0,
  );
  await close();
  await page.getByRole("button", { name: "Collapse sidebar" }).click();
  check(
    "Sidebar collapses",
    (await page.locator(".sidebar-collapsed").count()) === 1,
  );
  await page.getByRole("button", { name: "Expand sidebar" }).click();
  await page.getByPlaceholder("Filter conversations").fill("Enterprise");
  check(
    "History filters by scenario",
    (await page.locator(".history-item").count()) === 1,
  );
  await page.locator(".history-item").click();
  check(
    "History opens selected synthetic case",
    (await page.locator(".messages").innerText()).includes("negotiated"),
  );
  await page.getByPlaceholder("Filter conversations").fill("");
  await page
    .getByRole("button", { name: "Search commands", exact: true })
    .last()
    .click();
  await page
    .getByRole("textbox", { name: "Filter commands" })
    .fill("new conversation");
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("Enter");
  await page
    .getByRole("heading", { name: "A little context goes a long way." })
    .waitFor();
  check("Command palette creates working empty fixture conversation", true);
  await page
    .locator("#message")
    .fill("<img src=x onerror=alert(1)> What is the refund window?");
  await page.getByRole("button", { name: "Send message" }).click();
  await page.getByRole("button", { name: "Stop", exact: true }).waitFor();
  await page.getByRole("button", { name: "Stop", exact: true }).click();
  check(
    "Fixture Stop exposes deliberate retry",
    (await page
      .getByRole("button", { name: "Retry fixture answer" })
      .count()) === 1,
  );
  await page.getByRole("button", { name: "Retry fixture answer" }).click();
  await page.waitForFunction(
    () => !document.querySelector('[aria-label="Live fixture answer"]'),
  );
  check(
    "Fixture Retry retains one user question",
    (await page.locator(".user-row").count()) === 1,
  );
  check(
    "Untrusted user text renders as text, not HTML",
    (await page.locator(".messages img").count()) === 0 &&
      (await page.locator(".user-row").innerText()).includes("<img"),
  );
  check(
    "Completion announcement is separate from token stream",
    (await page
      .locator('[role="status"]')
      .allTextContents()
      .then((x) => x.some((s) => s.includes("response complete")))) &&
      (await page.locator(".messages").getAttribute("aria-live")) === "off",
  );
  await page.getByRole("button", { name: "Knowledge", exact: true }).click();
  await page
    .getByRole("textbox", { name: "Search public guides" })
    .fill("refund window");
  check(
    "Knowledge search filters public fixture guides",
    (await page.locator(".knowledge-option").count()) === 1,
  );
  await close();
  await page
    .getByRole("button", { name: "Appearance and workspace", exact: true })
    .click();
  await page.getByRole("radio", { name: "system", exact: true }).check();
  await close();
  await page.emulateMedia({ colorScheme: "dark", reducedMotion: "reduce" });
  await page.waitForFunction(
    () => document.documentElement.dataset.theme === "dark",
  );
  check(
    "System theme follows dark preference",
    (await page.getAttribute("html", "data-theme")) === "dark",
  );
  await page.emulateMedia({ colorScheme: "light", reducedMotion: "reduce" });
  await page.waitForFunction(
    () => document.documentElement.dataset.theme === "light",
  );
  check("System theme follows changed light preference", true);
  await page.setViewportSize({ width: 375, height: 844 });
  await page.getByRole("button", { name: "Open navigation" }).click();
  await page.getByRole("dialog", { name: "Workspace navigation" }).waitFor();
  await page.getByRole("button", { name: "About this demo" }).last().click();
  await page.getByRole("dialog", { name: "About SupportLoop" }).waitFor();
  check("Mobile navigation opens real help content", true);
  await close();
  await page.setViewportSize({ width: 375, height: 500 });
  await page.locator("#message").focus();
  await page
    .locator("#message")
    .evaluate((el) => el.scrollIntoView({ block: "nearest" }));
  const sendBounds = await page
    .getByRole("button", { name: "Send message" })
    .boundingBox();
  check(
    "Short mobile viewport retains a reachable composer",
    sendBounds && sendBounds.y + sendBounds.height <= 500,
  );
  check(
    "Short mobile viewport retains readable transcript",
    await page.locator(".messages").evaluate((el) => el.clientHeight >= 100),
  );
  check(
    "No fixture provider, database, external or microphone request",
    report.requests.length === 0,
  );
  check("No browser runtime errors", report.errors.length === 0);
  await context.close();
} catch (error) {
  report.failure = String(error.stack ?? error);
  throw error;
} finally {
  await browser.close();
  await fs.writeFile(
    path.join(output, "verification.json"),
    JSON.stringify(report, null, 2) + "\n",
  );
}
console.log(
  `${report.checks.length} browser assertions passed; ${report.screenshots.length} responsive/theme screenshots; zero API calls.`,
);
