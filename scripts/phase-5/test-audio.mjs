import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import { decodeSpeechFrame } from "../../apps/web/src/voice-protocol.ts";
for (const rate of [16000, 44100, 48000]) {
  let Processor;
  const frames = [];
  const context = {
    sampleRate: rate,
    Int16Array,
    Math,
    AudioWorkletProcessor: class {
      port = { postMessage: (value) => frames.push(value) };
    },
    registerProcessor: (_, value) => {
      Processor = value;
    },
  };
  vm.runInNewContext(
    fs.readFileSync("apps/web/public/voice-capture.js", "utf8"),
    context,
  );
  const processor = new Processor();
  for (let n = 0; n < Math.ceil(rate / 128); n++) {
    const out = new Float32Array(128).fill(1);
    processor.process([[new Float32Array(128).fill(0.1)]], [[out]]);
    assert.ok(
      out.every((v) => v === 0),
      "Microphone must not feed speakers",
    );
  }
  assert.equal(frames.length, 10);
  assert.ok(frames.every((frame) => Math.abs(frame.rms - 0.1) < 0.00001));
  assert.ok(frames.every((frame) => frame.pcm.byteLength === 3200));
}
const id = "01234567-89ab-cdef-0123-456789abcdef";
const frame = new ArrayBuffer(28);
const view = new DataView(frame);
view.setUint32(0, 4);
view.setUint32(20, 2);
new Uint8Array(frame, 4, 16).set(Buffer.from(id.replaceAll("-", ""), "hex"));
view.setInt16(24, -32768, true);
view.setInt16(26, 16384, true);
assert.deepEqual(Array.from(decodeSpeechFrame(frame, 4, id, 2)), [-1, 0.5]);
assert.equal(decodeSpeechFrame(frame, 3, id, 2), null);
assert.equal(decodeSpeechFrame(frame, 4, id, 1), null);
assert.equal(decodeSpeechFrame(frame, 4, "wrong-turn", 2), null);
assert.equal(decodeSpeechFrame(new ArrayBuffer(5000), 4, id, 2), null);
console.log(
  "Passed resampling at three input rates, silent monitoring, and stale/gapped audio rejection.",
);
