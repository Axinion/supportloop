// Hook-level resource tests with fake audio/media/socket objects. No real browser or microphone.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import ts from "typescript";

const code = ts.transpileModule(
  fs.readFileSync("apps/web/src/use-voice.ts", "utf8"),
  {
    compilerOptions: {
      target: ts.ScriptTarget.ES2022,
      module: ts.ModuleKind.ES2022,
    },
  },
).outputText;
const session = {
  id: "synthetic",
  generation: 0,
  version: 1,
  mode: "voice",
  last_run: null,
};
async function harness(media, brokenAudio = false) {
  const audit = {
    state: {},
    tracks: 0,
    contexts: 0,
    sources: 0,
    worklets: 0,
    sockets: 0,
    timers: 0,
    sent: [],
  };
  const effects = [];
  let socket;
  class Audio {
    constructor() {
      if (brokenAudio) throw new Error("blocked");
      this.currentTime = 0;
      this.audioWorklet = { addModule: async () => {} };
    }
    createAnalyser() {
      return {
        fftSize: 8,
        connect() {},
        disconnect() {},
        getFloatTimeDomainData(a) {
          a.fill(0);
        },
      };
    }
    createMediaStreamSource() {
      return {
        connect() {},
        disconnect() {
          audit.sources++;
        },
      };
    }
    async resume() {}
    async close() {
      audit.contexts++;
    }
  }
  class Work {
    constructor() {
      this.port = { onmessage: null };
    }
    connect() {}
    disconnect() {
      audit.worklets++;
    }
  }
  class Socket {
    static OPEN = 1;
    constructor() {
      socket = this;
      this.readyState = 1;
      this.bufferedAmount = 0;
    }
    close() {
      audit.sockets++;
    }
    send(value) {
      audit.sent.push(JSON.parse(value));
    }
    addEventListener() {}
  }
  const context = vm.createContext({
    window: {
      isSecureContext: true,
      AudioContext: Audio,
      addEventListener() {},
      removeEventListener() {},
    },
    navigator: { mediaDevices: { getUserMedia: media } },
    AudioContext: Audio,
    AudioWorkletNode: Work,
    WebSocket: Socket,
    location: { protocol: "http:", host: "local" },
    performance,
    DOMException,
    Float32Array,
    ArrayBuffer,
    DataView,
    Uint8Array,
    requestAnimationFrame: () => 1,
    cancelAnimationFrame() {},
    setTimeout: () => ++audit.timers,
    clearTimeout() {
      audit.timers = Math.max(0, audit.timers - 1);
    },
  });
  const react = new vm.SyntheticModule(
    ["useState", "useRef", "useEffect"],
    function () {
      this.setExport("useState", (initial) => {
        audit.state = initial;
        return [
          initial,
          (updater) => {
            audit.state =
              typeof updater === "function" ? updater(audit.state) : updater;
          },
        ];
      });
      this.setExport("useRef", (initial) => ({ current: initial }));
      this.setExport("useEffect", (fn) => effects.push(fn));
    },
    { context },
  );
  const api = new vm.SyntheticModule(
    ["api", "parseRunEvent"],
    function () {
      this.setExport("api", async () => session);
      this.setExport("parseRunEvent", JSON.parse);
    },
    { context },
  );
  const protocol = new vm.SyntheticModule(
    ["decodeSpeechFrame"],
    function () {
      this.setExport("decodeSpeechFrame", () => null);
    },
    { context },
  );
  const module = new vm.SourceTextModule(code, { context });
  await module.link((name) =>
    name === "react" ? react : name === "./api" ? api : protocol,
  );
  await module.evaluate();
  const hook = module.namespace.useVoice(session, () => {});
  return {
    hook,
    audit,
    effects,
    get socket() {
      return socket;
    },
  };
}
let h = await harness(async () => {
  throw new DOMException("denied", "NotAllowedError");
});
await h.hook.start();
assert.match(h.audit.state.error, /site settings/);
assert.equal(h.audit.state.active, false);
assert.equal(h.audit.contexts, 1);
let resolveMedia, requested;
const permissionRequested = new Promise((resolve) => {
  requested = resolve;
});
let stopped = 0;
h = await harness(
  () =>
    new Promise((resolve) => {
      resolveMedia = resolve;
      requested();
    }),
);
const starting = h.hook.start();
await permissionRequested;
h.hook.stop();
resolveMedia({
  getTracks: () => [
    {
      stop() {
        stopped++;
      },
    },
  ],
});
await starting;
assert.equal(stopped, 1, "Late microphone permission must release its track");
assert.equal(h.audit.contexts, 1);
assert.equal(h.socket, undefined, "Late permission cannot open a socket");
const track = {
  onended: null,
  stop() {
    stopped++;
  },
};
h = await harness(async () => ({ getTracks: () => [track] }));
await h.hook.start();
h.socket.onmessage({ data: JSON.stringify({ type: "ready", epoch: 0 }) });
assert.equal(h.audit.state.active, true);
h.socket.readyState = 3;
h.socket.onclose();
assert.equal(h.audit.state.active, false);
assert.match(h.audit.state.error, /Reconnect/);
assert.equal(h.audit.contexts, 1);
assert.equal(h.audit.sources, 1);
assert.equal(h.audit.worklets, 1);
assert.equal(h.audit.sockets, 1);
assert.equal(h.audit.timers, 0);
h.hook.stop();
assert.equal(h.audit.contexts, 1, "Repeated cleanup is idempotent");
h = await harness(async () => ({ getTracks: () => [track] }));
await h.hook.start();
h.socket.onmessage({ data: JSON.stringify({ type: "ready", epoch: 0 }) });
h.hook.stop();
assert.deepEqual(h.audit.sent, [{ type: "end" }]);
h.hook.stop();
assert.equal(h.audit.sent.length, 1, "End is sent once before socket cleanup");
assert.equal(h.audit.sockets, 1);
h = await harness(async () => ({ getTracks: () => [track] }));
await h.hook.start();
h.socket.onmessage({ data: JSON.stringify({ type: "ready", epoch: 0 }) });
const finishModeChange = h.hook.suspend();
assert.deepEqual(h.audit.sent, [{ type: "end" }]);
assert.equal(h.audit.sockets, 0, "Mode mutation controls final socket close");
finishModeChange();
assert.equal(h.audit.sockets, 1);
h = await harness(async () => ({ getTracks: () => [track] }), true);
await h.hook.start();
assert.match(h.audit.state.error, /Audio could not open/);
assert.equal(h.audit.contexts, 0);
console.log(
  "Passed denied permission, late permission, disconnect resource cleanup, idempotent stop, and AudioContext failure recovery.",
);
