// Downsample the browser's actual input rate to 16kHz, then emit 100ms PCM frames.
class SupportCapture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.phase = 0;
    this.sum = 0;
    this.count = 0;
    this.used = 0;
    this.pcm = new Int16Array(1600);
    this.energy = 0;
  }
  process(inputs, outputs) {
    for (const channel of outputs[0] ?? []) channel.fill(0);
    for (const sample of inputs[0]?.[0] ?? []) {
      this.sum += sample;
      this.count++;
      this.phase += 16000;
      if (this.phase >= sampleRate) {
        this.phase -= sampleRate;
        const value = Math.max(-1, Math.min(1, this.sum / this.count));
        this.sum = 0;
        this.count = 0;
        this.pcm[this.used++] = Math.round(value * 32767);
        this.energy += value * value;
        if (this.used === 1600) {
          this.port.postMessage(
            { pcm: this.pcm.buffer, rms: Math.sqrt(this.energy / 1600) },
            [this.pcm.buffer],
          );
          this.pcm = new Int16Array(1600);
          this.used = 0;
          this.energy = 0;
        }
      }
    }
    return true;
  }
}
registerProcessor("support-capture", SupportCapture);
