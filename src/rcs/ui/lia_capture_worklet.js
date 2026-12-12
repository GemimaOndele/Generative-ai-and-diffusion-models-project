// Lia microphone capture: the AudioContext runs at 16 kHz, so frames are already
// at the sample rate Silero VAD and Whisper expect. Audio stays in this tab.
class LiaCapture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.frame = new Float32Array(512);
    this.filled = 0;
  }
  process(inputs) {
    const channel = inputs[0] && inputs[0][0];
    if (!channel) return true;
    let offset = 0;
    while (offset < channel.length) {
      const take = Math.min(512 - this.filled, channel.length - offset);
      this.frame.set(channel.subarray(offset, offset + take), this.filled);
      this.filled += take; offset += take;
      if (this.filled === 512) {
        this.port.postMessage(this.frame, [this.frame.buffer]);
        this.frame = new Float32Array(512);
        this.filled = 0;
      }
    }
    return true;
  }
}
registerProcessor("lia-capture", LiaCapture);
