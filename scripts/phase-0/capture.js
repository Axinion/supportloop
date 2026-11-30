class MicCapture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.buffer = new Int16Array(800);
    this.used = 0;
    this.energy = 0;
  }
  process(inputs) {
    for (const sample of inputs[0]?.[0] ?? []) {
      this.buffer[this.used++] = Math.round(Math.max(-1, Math.min(1, sample)) * 32767);
      this.energy += sample * sample;
      if (this.used === this.buffer.length) {
        this.port.postMessage({pcm: this.buffer, rms: Math.sqrt(this.energy / this.used)});
        this.used = 0;
        this.energy = 0;
      }
    }
    return true;
  }
}
registerProcessor("mic-capture", MicCapture);
