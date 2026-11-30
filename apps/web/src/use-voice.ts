import { decodeSpeechFrame } from "./voice-protocol";
import { useEffect, useRef, useState } from "react";
import { api, type Session, type RunEvent, parseRunEvent } from "./api";

type VoiceState = {
  active: boolean;
  busy: boolean;
  status: string;
  partial: string;
  final: string;
  input: number;
  output: number;
  steps: string[];
  firstAudioMs: number | null;
  stopMs: number | null;
  inputWave: number[];
  outputWave: number[];
  error: string;
};
const INITIAL: VoiceState = {
  active: false,
  busy: false,
  status: "Microphone off",
  partial: "",
  final: "",
  input: 0,
  output: 0,
  steps: [],
  firstAudioMs: null,
  stopMs: null,
  inputWave: [],
  outputWave: [],
  error: "",
};
type Wire = {
  type: string;
  epoch: number;
  session?: Session;
  runId?: string;
  turnId?: string;
  text?: string;
  event?: RunEvent;
  detail?: string;
  sampleRate?: number;
  speechEngine?: string;
  generation?: number;
};
type Connection = {
  closed: boolean;
  context: AudioContext;
  socket?: WebSocket;
  stream?: MediaStream;
  work?: AudioWorkletNode;
  source?: AudioNode;
  fixture?: AudioBufferSourceNode;
  analyser: AnalyserNode;
  sources: Set<AudioBufferSourceNode>;
  frame: number;
  timer?: ReturnType<typeof setTimeout>;
  epoch: number;
  runId: string;
  audioRun: string;
  rate: number;
  sequence: number;
  next: number;
  ready: boolean;
  voiced: number;
  bargeSent: boolean;
  busy: boolean;
  finalAt: Map<string, number>;
  requestAt: Map<string, number>;
  spoken: Set<string>;
  seen: Set<string>;
  generation: number;
  sessionId: string;
};

export function useVoice(
  session: Session | null,
  onSession: (s: Session) => void,
) {
  const [state, setState] = useState(INITIAL);
  const refs = useRef({
    session,
    onSession,
    connection: null as Connection | null,
  });
  refs.current.session = session;
  refs.current.onSession = onSession;
  const update = (patch: Partial<VoiceState>) =>
    setState((value) => ({ ...value, ...patch }));
  function apply(value: Session) {
    const now = refs.current.session;
    if (
      now &&
      value.id === now.id &&
      value.generation === now.generation &&
      value.mode === now.mode &&
      value.version >= now.version
    )
      refs.current.onSession(value);
  }
  function silence(s: Connection) {
    const began = performance.now();
    for (const source of s.sources) {
      try {
        source.stop();
      } catch {
        /* Already ended */
      }
      source.disconnect();
    }
    s.sources.clear();
    s.next = s.context.currentTime;
    s.audioRun = "";
    return performance.now() - began;
  }
  function control(s: Connection, value: object) {
    if (s.socket?.readyState === WebSocket.OPEN)
      s.socket.send(JSON.stringify(value));
  }
  function interrupt() {
    const s = refs.current.connection;
    if (!s || s.closed || !s.ready) return;
    const elapsed = silence(s);
    s.epoch++;
    s.busy = false;
    s.bargeSent = true;
    control(s, { type: "interrupt", epoch: s.epoch });
    if (s.runId)
      control(s, {
        type: "metrics",
        runId: s.runId,
        values: { browser_stop_ms: elapsed },
      });
    update({
      busy: false,
      status: "Listening · reply interrupted",
      stopMs: elapsed,
      output: 0,
      partial: "",
    });
  }
  function cleanup(closeSocket = true): () => void {
    const s = refs.current.connection;
    if (!s || s.closed) return () => undefined;
    // Release the server recognizer even when a proxy delays the close frame.
    if (closeSocket) control(s, { type: "end" });
    refs.current.connection = null;
    s.closed = true;
    clearTimeout(s.timer);
    cancelAnimationFrame(s.frame);
    silence(s);
    s.work && (s.work.port.onmessage = null);
    try {
      s.fixture?.stop();
    } catch {
      /* Fixture may not have started */
    }
    s.stream?.getTracks().forEach((track) => track.stop());
    s.source?.disconnect();
    s.work?.disconnect();
    s.analyser.disconnect();
    if (closeSocket) s.socket?.close();
    void s.context.close().catch(() => undefined);
    update({
      active: false,
      busy: false,
      status: "Microphone off",
      partial: "",
      input: 0,
      output: 0,
    });
    return () => s.socket?.close();
  }
  function stop() {
    const s = refs.current.connection;
    cleanup(true);
    if (s?.socket)
      s.socket.addEventListener(
        "close",
        () => {
          void api<Session>("/api/sessions/" + s.sessionId)
            .then(apply)
            .catch(() => undefined);
        },
        { once: true },
      );
  }
  function suspend() {
    return cleanup(false);
  }
  async function start(synthetic = false) {
    if (refs.current.connection || !session || session.mode !== "voice") return;
    if (
      !window.isSecureContext ||
      !window.AudioContext ||
      !navigator.mediaDevices?.getUserMedia
    ) {
      update({
        error:
          "Voice needs a secure browser with microphone and AudioWorklet support. Return to chat.",
      });
      return;
    }
    let context: AudioContext;
    try {
      context = new AudioContext();
    } catch {
      update({
        error:
          "Audio could not open. Close other audio apps, retry, or continue in chat.",
      });
      return;
    }
    const analyser = context.createAnalyser();
    analyser.connect(context.destination);
    const s: Connection = {
      closed: false,
      context,
      analyser,
      sources: new Set(),
      frame: 0,
      epoch: 0,
      runId: "",
      audioRun: "",
      rate: 16000,
      sequence: 0,
      next: 0,
      ready: false,
      voiced: 0,
      bargeSent: false,
      busy: false,
      finalAt: new Map(),
      requestAt: new Map(),
      spoken: new Set(
        session.last_run?.status === "completed" ? [session.last_run.id] : [],
      ),
      seen: new Set(),
      generation: session.generation,
      sessionId: session.id,
    };
    refs.current.connection = s;
    update({
      ...INITIAL,
      active: true,
      status: synthetic
        ? "Starting synthetic speech test"
        : "Opening microphone",
    });
    const current = () => refs.current.connection === s && !s.closed;
    try {
      await context.resume();
      if (!synthetic) {
        const stream = await navigator.mediaDevices.getUserMedia({
          audio: {
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true,
            channelCount: 1,
          },
        });
        if (!current()) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        stream.getTracks().forEach((track) => {
          track.onended = () => {
            if (current()) {
              stop();
              update({
                error: "The microphone stopped. Reconnect or return to chat.",
              });
            }
          };
        });
        s.stream = stream;
        s.source = context.createMediaStreamSource(stream);
      }
      await context.audioWorklet.addModule("/voice-capture.js");
      if (!current()) return;
      s.work = new AudioWorkletNode(context, "support-capture");
      s.work.connect(context.destination);
      if (synthetic) {
        const response = await fetch("/api/voice-fixture");
        if (!response.ok) throw new Error("Synthetic fixture unavailable");
        const clip = await context.decodeAudioData(
          await response.arrayBuffer(),
        );
        if (!current()) return;
        const buffer = context.createBuffer(
          1,
          clip.length + context.sampleRate * 22,
          context.sampleRate,
        );
        buffer.copyToChannel(clip.getChannelData(0), 0);
        s.fixture = context.createBufferSource();
        s.fixture.buffer = buffer;
        s.fixture.loop = true;
        s.fixture.connect(s.work);
      } else s.source!.connect(s.work);
      const socket = (s.socket = new WebSocket(
        `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/api/sessions/${session.id}/voice`,
      ));
      socket.binaryType = "arraybuffer";
      const samples = new Float32Array(analyser.fftSize);
      let lastMeter = 0;
      function meter() {
        if (!current()) return;
        analyser.getFloatTimeDomainData(samples);
        if (performance.now() - lastMeter >= 100) {
          lastMeter = performance.now();
          const rms = Math.sqrt(
            samples.reduce((a, x) => a + x * x, 0) / samples.length,
          );
          setState((old) => ({
            ...old,
            output: rms,
            outputWave: [...old.outputWave.slice(-59), rms],
          }));
        }
        s.frame = requestAnimationFrame(meter);
      }
      meter();
      s.work.port.onmessage = ({
        data,
      }: {
        data: { pcm: ArrayBuffer; rms: number };
      }) => {
        if (!current()) return;
        setState((old) => ({
          ...old,
          input: data.rms,
          inputWave: [...old.inputWave.slice(-59), data.rms],
        }));
        s.voiced = data.rms > 0.025 ? s.voiced + 1 : 0;
        if (s.voiced === 0) s.bargeSent = false;
        if (s.voiced >= 2 && !s.bargeSent && (s.busy || s.sources.size))
          interrupt();
        if (s.ready && socket.readyState === WebSocket.OPEN) {
          if (socket.bufferedAmount > 64000) {
            update({ error: "Audio upload fell behind. Reconnect voice." });
            stop();
            return;
          }
          const frame = new ArrayBuffer(4 + data.pcm.byteLength);
          new DataView(frame).setUint32(0, s.epoch);
          new Uint8Array(frame, 4).set(new Uint8Array(data.pcm));
          socket.send(frame);
        }
      };
      socket.onmessage = ({ data }) => {
        if (!current()) return;
        if (data instanceof ArrayBuffer) {
          const pcm = decodeSpeechFrame(data, s.epoch, s.audioRun, s.sequence);
          if (!pcm) return;
          const id = s.audioRun;
          const sequence = s.sequence++;
          const buffer = context.createBuffer(1, pcm.length, s.rate);
          buffer.copyToChannel(new Float32Array(pcm), 0);
          const source = context.createBufferSource();
          source.buffer = buffer;
          source.connect(analyser);
          s.sources.add(source);
          const at = Math.max(context.currentTime + 0.04, s.next);
          s.next = at + buffer.duration;
          const playbackEpoch = s.epoch;
          source.onended = () => {
            s.sources.delete(source);
            source.disconnect();
            if (!s.sources.size && current() && s.epoch === playbackEpoch)
              update({ status: "Listening", output: 0 });
          };
          if (sequence === 0) {
            const requested = s.requestAt.get(id) ?? performance.now();
            const now = performance.now();
            const delay = now - requested + (at - context.currentTime) * 1000;
            const values: Record<string, number> = {
              browser_speech_request_to_first_audio_ms: delay,
            };
            if (s.finalAt.has(id))
              values.browser_final_to_first_audio_ms =
                now - s.finalAt.get(id)! + (at - context.currentTime) * 1000;
            control(s, { type: "metrics", runId: id, values });
            update({
              firstAudioMs: delay,
              status: "Speaking approved reply",
              error: "",
            });
          }
          source.start(at);
          return;
        }
        let msg: Wire;
        try {
          msg = JSON.parse(data);
        } catch {
          return;
        }
        if (!Number.isInteger(msg.epoch) || msg.epoch < s.epoch) return;
        if (msg.epoch > s.epoch) {
          silence(s);
          s.epoch = msg.epoch;
        }
        if (msg.type === "ready") {
          s.ready = true;
          s.fixture?.start();
          update({
            status: synthetic ? "Listening · synthetic input" : "Listening",
          });
          s.timer = setTimeout(stop, 60000);
        }
        if (msg.session) apply(msg.session);
        if (msg.type === "transcript.partial")
          update({ partial: msg.text ?? "" });
        if (msg.type === "transcript.final" && msg.runId) {
          s.runId = msg.runId;
          s.finalAt.set(msg.runId, performance.now());
          s.busy = true;
          update({
            partial: "",
            final: msg.text ?? "",
            busy: true,
            status: "Checking your request",
            steps: [],
            error: "",
          });
        }
        if (msg.type === "event" && msg.event) {
          const event = parseRunEvent(
            JSON.stringify(msg.event),
            s.sessionId,
            msg.event.runId,
          );
          const key = event.runId + ":" + event.sequence;
          if (s.seen.has(key)) return;
          s.seen.add(key);
          if ("label" in event.payload) update({ status: event.payload.label });
          if ("name" in event.payload) {
            const detail = event.payload.detail;
            setState((old) => ({
              ...old,
              steps: [...old.steps.slice(-15), detail],
            }));
          }
          if (
            ["run.completed", "run.failed", "run.cancelled"].includes(
              event.type,
            )
          ) {
            s.busy = false;
            update({ busy: false, status: "Listening" });
          }
        }
        if (msg.type === "audio.start" && msg.runId) {
          s.busy = false;
          update({ busy: false });
          silence(s);
          s.audioRun = msg.runId;
          s.runId = msg.runId;
          s.sequence = 0;
          s.rate = msg.sampleRate ?? 16000;
        }
        if (msg.type === "error") {
          s.busy = false;
          update({
            error: msg.detail ?? "Voice connection failed.",
            busy: false,
            status: "Listening",
          });
        }
        if (msg.type === "interrupted")
          update({
            busy: false,
            partial: "",
            status: "Listening · reply interrupted",
          });
      };
      socket.onclose = () => {
        if (!current()) return;
        stop();
        update({
          error:
            "Voice connection ended. Reconnect after a few seconds to continue with saved context.",
        });
        void api<Session>("/api/sessions/" + s.sessionId)
          .then(apply)
          .catch(() => undefined);
      };
      socket.onerror = () => {
        if (current())
          update({
            error:
              "Voice could not connect. Wait a few seconds and reconnect, or continue in chat.",
          });
      };
    } catch (problem) {
      if (current()) {
        stop();
        update({
          error:
            problem instanceof DOMException &&
            problem.name === "NotAllowedError"
              ? "Microphone access was denied. Allow microphone access in this browser’s site settings, then select Start voice again. You can keep using chat."
              : "Voice could not start. Check the microphone and speech setup, then reconnect.",
        });
      }
    }
  }
  useEffect(() => {
    setState(INITIAL);
  }, [session?.id, session?.generation]);
  useEffect(
    () => () => stop(),
    [session?.id, session?.generation, session?.mode],
  );
  useEffect(() => {
    const leave = () => stop();
    window.addEventListener("pagehide", leave);
    return () => window.removeEventListener("pagehide", leave);
  }, []);
  useEffect(() => {
    const s = refs.current.connection;
    const run = session?.last_run;
    if (
      s?.ready &&
      !s.closed &&
      run?.status === "completed" &&
      !s.spoken.has(run.id)
    ) {
      s.spoken.add(run.id);
      s.requestAt.set(run.id, performance.now());
      s.runId = run.id;
      s.busy = true;
      update({ busy: true, status: "Preparing approved speech" });
      control(s, { type: "speak", runId: run.id });
    }
  }, [session?.last_run?.id, session?.last_run?.status, state.status]);
  return { ...state, start, stop, suspend, interrupt };
}
