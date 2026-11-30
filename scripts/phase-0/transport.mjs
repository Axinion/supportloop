import assert from "node:assert/strict";

async function main() {
  const base = new URL(process.env.PHASE0_BASE_URL || "http://127.0.0.1:8765");
  assert(!base.username && !base.password);
  assert(base.protocol === "https:" || (base.protocol === "http:" && ["localhost", "127.0.0.1"].includes(base.hostname)));
  const events = new URL("/probe/events", base);
  const start = performance.now();
  const response = await fetch(events, {method: "POST", signal: AbortSignal.timeout(90000)});
  assert(response.ok && response.headers.get("content-type")?.startsWith("text/event-stream"));
  let buffer = "";
  const times = [], values = [];
  for await (const text of response.body.pipeThrough(new TextDecoderStream())) {
    buffer += text;
    let end;
    while ((end = buffer.indexOf("\n\n")) >= 0) {
      values.push(buffer.slice(0, end).match(/^data: (\d+)$/m)?.[1]);
      times.push(Math.round(performance.now() - start));
      buffer = buffer.slice(end + 2);
    }
  }
  assert.deepEqual(values, ["0", "1", "2"]);
  assert(times[2] - times[0] >= 200, "Possible proxy buffering");
  const controller = new AbortController();
  const partial = await fetch(events, {method: "POST", signal: AbortSignal.any([controller.signal, AbortSignal.timeout(10000)])});
  const reader = partial.body.getReader();
  assert(!(await reader.read()).done);
  controller.abort();
  await assert.rejects(reader.read(), {name: "AbortError"});
  const target = new URL("/probe/ws", base);
  target.protocol = base.protocol === "https:" ? "wss:" : "ws:";
  await new Promise((resolve, reject) => {
    const ws = new WebSocket(target);
    const timer = setTimeout(() => { ws.close(); reject(Error("WebSocket timeout")); }, 8000);
    let pong = false;
    ws.onopen = () => ws.send("ping");
    ws.onmessage = e => { pong = e.data === "pong"; };
    ws.onerror = () => { clearTimeout(timer); reject(Error("WebSocket failed")); };
    ws.onclose = () => { clearTimeout(timer); pong ? resolve() : reject(Error("Missing pong")); };
  });
  console.log(JSON.stringify({sseArrivalMs: times, clientAborted: true, websocket: "pong"}));
}
main().catch(e => { console.error("Transport check failed:", e.name, ["WebSocket timeout", "WebSocket failed", "Missing pong", "Possible proxy buffering"].includes(e.message) ? e.message : (e.code ?? "")); process.exitCode = 1; });
