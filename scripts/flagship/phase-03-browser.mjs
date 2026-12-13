// One browser, one context, one page. UI checks use sanitized recordings captured
// by the real DB suite; this read-only HTTP fixture is not authorization proof.
import assert from "node:assert/strict";
import fs from "node:fs/promises";
import { writeFileSync } from "node:fs";
import path from "node:path";
import http from "node:http";
import { chromium } from "playwright-core";
const output = path.resolve(process.argv[2] ?? ".local/phase03/browser");
await fs.mkdir(output, { recursive: true });
const recordings = await Promise.all(
  ["timeout", "recovered", "grounded", "action", "escalation"].map(
    async (name) =>
      JSON.parse(
        await fs.readFile(`.local/phase03/recordings/${name}.json`, "utf8"),
      ),
  ),
);
const recovered = recordings[1];
const report = {
  provenance:
    "actual built UI; sanitized controlled DB-test recordings served by a read-only localhost fixture; no live backend authorization or model-quality claim",
  checks: [],
  requests: [],
  errors: [],
  screenshots: [],
};
const check = (name, value = true) => {
  assert.ok(value, name);
  report.checks.push(name);
  writeFileSync(
    path.join(output, "progress.json"),
    JSON.stringify(report, null, 2) + "\n",
  );
};
const types = {
  ".html": "text/html",
  ".js": "application/javascript",
  ".css": "text/css",
  ".woff2": "font/woff2",
  ".woff": "font/woff",
};
const sources = JSON.parse(
  await fs.readFile("apps/web/src/fixtures/public-demo.json", "utf8"),
).sources;
const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, "http://localhost");
  const json = (data, status = 200) => {
    res.writeHead(status, { "Content-Type": "application/json" });
    res.end(JSON.stringify(data));
  };
  try {
    if (url.pathname.startsWith("/api/")) {
      report.requests.push({ method: req.method, path: url.pathname });
      if (req.method !== "GET")
        return json({ detail: "This fixture is read-only" }, 405);
      const match = url.pathname.match(
        /^\/api\/sessions\/([^/]+)\/trace-runs(?:\/([^/]+))?(\/export)?$/,
      );
      if (match) {
        const items = recordings.filter(
          (x) => x.summary.session_id === match[1],
        );
        if (!match[2]) {
          const matches = items.filter(
            (x) =>
              (!url.searchParams.get("status") ||
                x.summary.status === url.searchParams.get("status")) &&
              (!url.searchParams.get("q") ||
                [
                  x.summary.trace_id,
                  x.summary.response_kind,
                  x.summary.error_class,
                ].some((v) => v?.includes(url.searchParams.get("q")))),
          );
          const values = matches
            .filter(
              (x) =>
                x.summary.status === "completed" &&
                x.summary.duration_ms != null,
            )
            .map((x) => x.summary.duration_ms)
            .sort((a, b) => a - b);
          const quantile = (p) => {
            if (!values.length) return null;
            const index = (values.length - 1) * p;
            return (
              values[Math.floor(index)] +
              (values[Math.ceil(index)] - values[Math.floor(index)]) *
                (index % 1)
            );
          };
          // Short fixture pages exercise UI pagination without inventing records.
          matches.sort((a, b) =>
            b.summary.created_at.localeCompare(a.summary.created_at),
          );
          const cursor = url.searchParams.get("cursor");
          const start = cursor
            ? matches.findIndex((x) => x.summary.trace_id === cursor) + 1
            : 0;
          const rows = matches.slice(start, start + 1);
          return json({
            items: rows.map((x) => x.summary),
            next_cursor:
              start + 1 < matches.length ? rows.at(-1).summary.trace_id : null,
            stats: {
              sample_size: matches.length,
              measured_count: values.length,
              completed: matches.filter((x) => x.summary.status === "completed")
                .length,
              failed: matches.filter((x) => x.summary.status === "failed")
                .length,
              cancelled: 0,
              active: 0,
              p50_ms: quantile(0.5),
              p95_ms: quantile(0.95),
              scope:
                "current session generation; selected filters; monotonic completed measurements",
            },
          });
        }
        const recording = items.find((x) => x.summary.trace_id === match[2]);
        if (!recording) return json({ detail: "Trace unavailable" }, 404);
        if (match[3]) {
          if (url.searchParams.get("format") === "csv") {
            res.writeHead(200, { "Content-Type": "text/csv" });
            return res.end(
              `trace_id,status\n${recording.summary.trace_id},${recording.summary.status}\n`,
            );
          }
          return json(recording.summary);
        }
        const after = Number(url.searchParams.get("after") ?? 0);
        const remaining = recording.events.filter((x) => x.sequence > after);
        const events = remaining.slice(0, 3);
        return json({
          ...recording,
          events,
          next_after: remaining.length > 3 ? events.at(-1).sequence : null,
        });
      }
      if (url.pathname.startsWith("/api/sources/")) {
        const source = sources.find(
          (x) => x.id === url.pathname.split("/").at(-1),
        );
        return source
          ? json(source)
          : json({ detail: "Source unavailable" }, 404);
      }
      return json({ detail: "Unknown fixture route" }, 404);
    }
    const file = path.resolve(
      "apps/web/dist",
      url.pathname === "/" ? "index.html" : url.pathname.slice(1),
    );
    if (!file.startsWith(path.resolve("apps/web/dist") + path.sep))
      return json({}, 404);
    res.writeHead(200, {
      "Content-Type": types[path.extname(file)] ?? "application/octet-stream",
    });
    res.end(await fs.readFile(file));
  } catch (e) {
    report.errors.push(String(e));
    json({ detail: "Fixture unavailable" }, 500);
  }
});
await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
const origin = `http://127.0.0.1:${server.address().port}`;
if (process.argv.includes("--serve")) {
  console.log(
    JSON.stringify({
      origin,
      session: recovered.summary.session_id,
      provenance: report.provenance,
    }),
  );
  await new Promise((resolve) => {
    process.once("SIGTERM", resolve);
    process.once("SIGINT", resolve);
  });
  server.closeAllConnections();
  await new Promise((resolve) => server.close(resolve));
  await fs.writeFile(
    path.join(output, "server-report.json"),
    JSON.stringify(report, null, 2) + "\n",
  );
  process.exit(0);
}
let browser;
try {
  browser = await chromium.launch({
    executablePath:
      "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    headless: true,
    args: [
      "--disable-gpu",
      "--renderer-process-limit=1",
      "--js-flags=--max-old-space-size=96",
    ],
  });
  const context = await browser.newContext({
    viewport: { width: 1440, height: 1000 },
    reducedMotion: "reduce",
    timezoneId: "America/Chicago",
    acceptDownloads: true,
  });
  await context.route("**/*", (route) =>
    new URL(route.request().url()).origin === origin
      ? route.continue()
      : route.abort(),
  );
  let page = await context.newPage();
  function watchPage() {
    page.setDefaultTimeout(10000);
    page.on("pageerror", (e) => {
      report.errors.push(e.message);
      writeFileSync(
        path.join(output, "progress.json"),
        JSON.stringify(report, null, 2) + "\n",
      );
    });
  }
  watchPage();
  let currentSession = null;
  const open = async (recording) => {
    if (currentSession && currentSession !== recording.summary.session_id) {
      await page.close();
      page = await context.newPage();
      watchPage();
    }
    currentSession = recording.summary.session_id;
    await page.goto(
      `${origin}/?mode=live&workspace=traces&session=${recording.summary.session_id}`,
    );
    await page.waitForFunction(
      () =>
        document.querySelector(".trace-run") &&
        !document.querySelector(".trace-run").disabled,
    );
  };
  const capture = async (name) => {
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: path.join(output, name + ".png") });
    report.screenshots.push(name + ".png");
  };
  await open(recovered);
  check(
    "Scoped list renders controlled run provenance",
    (await page.locator(".trace-run").allTextContents()).some((x) =>
      x.includes("controlled test"),
    ),
  );
  const firstTrace = await page.locator(".trace-run code").innerText();
  await page.getByRole("button", { name: "Next runs", exact: true }).click();
  await page.waitForFunction(
    (prefix) =>
      document.querySelector(".trace-run code")?.textContent !== prefix &&
      !document.querySelector(".trace-run")?.disabled,
    firstTrace,
  );
  check("Run pagination changes the recorded reference");
  await page
    .getByRole("button", { name: "Previous runs", exact: true })
    .click();
  await page.waitForFunction(
    (prefix) =>
      document.querySelector(".trace-run code")?.textContent === prefix &&
      !document.querySelector(".trace-run")?.disabled,
    firstTrace,
  );
  check("Previous run page restores the original reference");
  check(
    "Workspace selector identifies session traces",
    await page.getByText("Session traces", { exact: true }).isVisible(),
  );
  await capture("trace-list-1440-light");
  await page.getByLabel("Filter run status").selectOption("failed");
  await page.waitForFunction(
    () =>
      document.querySelectorAll(".trace-run").length === 1 &&
      !document.querySelector(".trace-run").disabled,
  );
  check(
    "Failed filter shows the recorded timeout",
    (await page.locator(".trace-run").allTextContents()).length === 1 &&
      (await page.locator(".trace-run").innerText()).includes("timeout"),
  );
  await page.locator(".trace-run").click();
  await page
    .getByRole("button", { name: "Play recording", exact: true })
    .waitFor();
  check(
    "Actionable recovery hint is visible",
    await page.locator(".trace-recovery").isVisible(),
  );
  const before = report.requests.length;
  await page
    .getByRole("button", { name: "Play recording", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Pause replay", exact: true })
    .waitFor();
  await page.getByRole("button", { name: "Pause replay", exact: true }).click();
  const seekBefore = Number(
    await page.getByLabel("Seek recorded event").inputValue(),
  );
  await page.getByLabel("Seek recorded event").press("ArrowRight");
  check(
    "Keyboard seeking advances the selected event",
    Number(await page.getByLabel("Seek recorded event").inputValue()) >
      seekBefore,
  );
  check(
    "Playback, pause and seek are local only",
    report.requests.length === before,
  );
  check(
    "At most 100 event rows are mounted",
    (await page.locator(".trace-event").count()) <= 100,
  );
  check(
    "Private prompts and message text are absent",
    !(await page.locator(".trace-explorer").innerText()).includes(
      "A stable first sentence.",
    ),
  );
  const firstSequence = await page
    .locator(".trace-event-sequence")
    .first()
    .innerText();
  await page.getByRole("button", { name: "Next events", exact: true }).click();
  await page.waitForFunction(
    (first) =>
      document.querySelector(".trace-event-sequence")?.textContent !== first,
    firstSequence,
  );
  check("Next events loads the next immutable sequence window");
  await page
    .getByRole("button", { name: "Previous events", exact: true })
    .click();
  await page.waitForFunction(
    (first) =>
      document.querySelector(".trace-event-sequence")?.textContent === first,
    firstSequence,
  );
  check("Previous events restores the same recorded sequence");
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "Summary JSON", exact: true }).click();
  const download = await downloadPromise;
  await download.saveAs(path.join(output, "summary.json"));
  const exported = JSON.parse(
    await fs.readFile(path.join(output, "summary.json"), "utf8"),
  );
  check(
    "Sanitized summary exports",
    exported.trace_id === recordings[0].summary.trace_id &&
      !("prompt" in exported),
  );
  const csvDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "Summary CSV", exact: true }).click();
  await (await csvDownload).saveAs(path.join(output, "summary.csv"));
  check(
    "CSV summary download contains the selected trace",
    (await fs.readFile(path.join(output, "summary.csv"), "utf8")).includes(
      recordings[0].summary.trace_id,
    ),
  );
  await capture("trace-recording-1440-light");
  await page
    .getByRole("button", { name: "All recorded runs", exact: true })
    .click();
  await page.getByLabel("Filter run status").selectOption("");
  await page
    .getByLabel("Search recorded runs")
    .fill(recovered.summary.trace_id.slice(0, 8));
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await page.waitForFunction(
    (prefix) =>
      document.querySelectorAll(".trace-run").length === 1 &&
      document.querySelector(".trace-run code")?.textContent === prefix &&
      !document.querySelector(".trace-run").disabled,
    recovered.summary.trace_id.slice(0, 8),
  );
  check(
    "Trace reference search filters the current session",
    (await page.locator(".trace-run").count()) === 1,
  );
  await page.locator(".trace-run").click();
  await page
    .getByRole("button", { name: "Play recording", exact: true })
    .waitFor();
  check(
    "Monotonic measurements are labeled",
    (await page.locator(".trace-metrics").innerText()).includes("monotonic"),
  );
  for (const [index, decision] of [
    [3, "action committed"],
    [4, "review created"],
  ]) {
    await open(recordings[index]);
    await page.locator(".trace-run").click();
    await page
      .getByRole("button", { name: "Play recording", exact: true })
      .waitFor();
    check(
      `Recorded ${decision} outcome renders`,
      (await page.locator(".trace-title").innerText()).toLowerCase() ===
        decision,
    );
  }
  await open(recordings[2]);
  await page.locator(".trace-run").click();
  await page.getByRole("button", { name: /BILL-5/ }).click();
  await page
    .getByRole("dialog", { name: "Source evidence", exact: true })
    .waitFor();
  check("Authorized versioned evidence opens in the existing source drawer");
  await page
    .getByRole("button", { name: "Close dialog", exact: true })
    .press("Escape");
  check(
    "Source drawer Escape restores keyboard focus",
    await page
      .getByRole("button", { name: /BILL-5/ })
      .evaluate((el) => el === document.activeElement),
  );
  await page
    .getByRole("button", { name: "Appearance and workspace", exact: true })
    .click();
  await page.getByRole("radio", { name: "dark", exact: true }).check();
  await page.getByRole("button", { name: "Close dialog", exact: true }).click();
  await capture("trace-recording-1440-dark");
  for (const theme of ["light", "dark"]) {
    if (theme === "light") {
      await page
        .getByRole("button", { name: "Appearance and workspace", exact: true })
        .click();
      await page.getByRole("radio", { name: theme, exact: true }).check();
      await page
        .getByRole("button", { name: "Close dialog", exact: true })
        .click();
    } else {
      await page.setViewportSize({ width: 1440, height: 1000 });
      await page
        .getByRole("button", { name: "Appearance and workspace", exact: true })
        .click();
      await page.getByRole("radio", { name: theme, exact: true }).check();
      await page
        .getByRole("button", { name: "Close dialog", exact: true })
        .click();
    }
    for (const width of [1440, 1024, 768, 375]) {
      await page.setViewportSize({ width, height: width === 375 ? 812 : 1000 });
      check(
        `No document overflow at ${width}px in ${theme}`,
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      );
      check(
        `Playback controls are reachable at ${width}px in ${theme}`,
        await page
          .getByRole("button", { name: "Play recording", exact: true })
          .isVisible(),
      );
      await capture(`trace-grounded-${width}-${theme}`);
      const playback = page.getByRole("button", {
        name: "Play recording",
        exact: true,
      });
      await playback.scrollIntoViewIfNeeded();
      const bounds = await playback.boundingBox();
      check(
        `Playback scrolls into the viewport at ${width}px in ${theme}`,
        bounds &&
          bounds.y >= 0 &&
          bounds.y + bounds.height <= (width === 375 ? 812 : 1000),
      );
      if (width === 375) {
        await capture(`trace-mobile-player-${theme}`);
        const exportButton = page.getByRole("button", {
          name: "Summary JSON",
          exact: true,
        });
        await exportButton.scrollIntoViewIfNeeded();
        const exportBounds = await exportButton.boundingBox();
        check(
          `Mobile exports are reachable in ${theme}`,
          exportBounds &&
            exportBounds.y >= 0 &&
            exportBounds.y + exportBounds.height <= 812,
        );
        await capture(`trace-mobile-export-${theme}`);
      }
    }
  }
  await page
    .getByRole("button", {
      name: "Reproduce in fresh offline sandbox",
      exact: true,
    })
    .click();
  await page
    .getByRole("button", { name: "Keep recording", exact: true })
    .press("Escape");
  check(
    "Sandbox dialog Escape restores focus without reproducing",
    await page
      .getByRole("button", {
        name: "Reproduce in fresh offline sandbox",
        exact: true,
      })
      .evaluate((el) => el === document.activeElement),
  );
  await page
    .getByRole("button", {
      name: "Reproduce in fresh offline sandbox",
      exact: true,
    })
    .click();
  await page
    .getByRole("button", { name: "Start new offline simulation", exact: true })
    .click();
  await page.getByText(/New offline simulation run/).waitFor();
  const simulation = new URL(page.url()).searchParams.get("simulation");
  check(
    "Explicit reproduction starts fresh offline state with a new ID",
    simulation &&
      simulation !== recovered.summary.trace_id &&
      new URL(page.url()).searchParams.get("mode") === "fixture",
  );
  check(
    "Reproduction and replay make no mutation or SSE requests",
    report.requests.every(
      (x) => x.method === "GET" && !x.path.endsWith("/events"),
    ),
  );
  check("No browser exceptions", report.errors.length === 0);
  await context.close();
} finally {
  if (browser) await browser.close();
  server.closeAllConnections();
  await new Promise((resolve) => server.close(resolve));
  await fs.writeFile(
    path.join(output, "verification.json"),
    JSON.stringify(report, null, 2) + "\n",
  );
}
console.log(
  `PASS: ${report.checks.length} serial browser assertions, ${report.screenshots.length} screenshots; replay POST/SSE count zero.`,
);
