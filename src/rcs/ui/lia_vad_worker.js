// Lia end-of-speech detection (Silero VAD v5, module worker, CPU/WASM).
// Kept apart from the speech engines so that barge-in stays responsive while
// Whisper or the voice synthesizer are busy.
const RUNTIME = new URL("/vendor/lia-runtime-1/", self.location.origin).href;
const ort = await import(RUNTIME + "ort.min.mjs");
ort.env.wasm.wasmPaths = RUNTIME;
ort.env.wasm.numThreads = 1;

const FRAME = 512, FRAME_MS = 32, CONTEXT = 64;
let session = null, state = null, sr = null, context = new Float32Array(CONTEXT);
let cfg = {start: 0.5, stop: 0.35, strictStart: 0.85, minSpeechFrames: 3, strictMinFrames: 8,
  endFrames: 25, prerollFrames: 10, maxFrames: 30000 / FRAME_MS, strict: false, manual: false};
let speaking = false, speechFrames = 0, silentFrames = 0, voiced = 0, chunks = [], preroll = [], announced = false;
let infer = 0, inferMs = 0, tail = [];

function resetState() {
  state = new ort.Tensor("float32", new Float32Array(2 * 128), [2, 1, 128]);
  context = new Float32Array(CONTEXT);
}

function reset() {
  speaking = false; speechFrames = 0; silentFrames = 0; voiced = 0; chunks = []; announced = false;
}

function finish(reason) {
  const total = chunks.reduce((n, c) => n + c.length, 0);
  const audio = new Float32Array(total);
  let at = 0;
  for (const c of chunks) { audio.set(c, at); at += c.length; }
  const voicedMs = voiced * FRAME_MS, silenceMs = silentFrames * FRAME_MS;
  if (announced && voiced >= cfg.minSpeechFrames + 2) {
    self.postMessage({type: "speech_end", audio, silence_ms: silenceMs, voiced_ms: voicedMs, reason,
      vad_tail: tail.map(x => Math.round(x * 100) / 100)}, [audio.buffer]);
  } else if (announced) {
    self.postMessage({type: "misfire", voiced_ms: voicedMs});
  }
  reset();
}

async function frame(samples) {
  const t = performance.now();
  // Silero VAD v5 expects each 512-sample window preceded by the last 64 samples of the
  // previous one (reference OnnxWrapper in snakers4/silero-vad). Without it the model
  // sees a discontinuity at every frame boundary and its speech probabilities drop.
  const input = new Float32Array(CONTEXT + FRAME);
  input.set(context); input.set(samples, CONTEXT);
  context = samples.slice(FRAME - CONTEXT);
  const out = await session.run({input: new ort.Tensor("float32", input, [1, CONTEXT + FRAME]), state, sr});
  state = out.stateN; infer++; inferMs += performance.now() - t;
  const p = out.output.data[0];
  // Last ~3 s of speech probabilities, kept for diagnostics of the end-of-turn decision.
  tail.push(p); if (tail.length > 96) tail.shift();
  const startAt = cfg.strict ? cfg.strictStart : cfg.start;
  const minFrames = cfg.strict ? cfg.strictMinFrames : cfg.minSpeechFrames;
  if (!speaking) {
    preroll.push(samples);
    if (preroll.length > cfg.prerollFrames) preroll.shift();
    if (p >= startAt) {
      speaking = true; speechFrames = 1; voiced = 1; silentFrames = 0; chunks = preroll.slice(); preroll = [];
    }
    return p;
  }
  chunks.push(samples);
  if (p >= cfg.stop) {
    silentFrames = 0;
    if (p >= startAt) speechFrames++;
    voiced++;
    if (!announced && speechFrames >= minFrames) {
      announced = true;
      self.postMessage({type: "speech_start", strict: cfg.strict, probability: p});
    }
  } else {
    silentFrames++;
    if (!announced && silentFrames > 4) { reset(); return p; }
  }
  if (announced && !cfg.manual && silentFrames >= cfg.endFrames) finish("silence");
  else if (chunks.length >= cfg.maxFrames) finish("max_length");
  return p;
}

let queue = Promise.resolve(), level = 0;
self.onmessage = event => {
  const msg = event.data || {};
  if (msg.op === "init") {
    queue = queue.then(async () => {
      try {
        const bytes = new Uint8Array(await (await fetch(RUNTIME + "silero_vad_v5.onnx")).arrayBuffer());
        session = await ort.InferenceSession.create(bytes, {executionProviders: ["wasm"]});
        sr = new ort.Tensor("int64", BigInt64Array.from([16000n]), []);
        resetState(); reset();
        self.postMessage({type: "ready"});
      } catch (error) {
        self.postMessage({type: "error", error: String(error && error.message || error).slice(0, 200)});
      }
    });
  } else if (msg.op === "config") {
    cfg = {...cfg, ...msg.config};
    if (msg.config.endMs) cfg.endFrames = Math.max(6, Math.round(msg.config.endMs / FRAME_MS));
  } else if (msg.op === "frame" && session) {
    const samples = msg.samples;
    queue = queue.then(async () => {
      const p = await frame(samples);
      if (++level % 8 === 0) self.postMessage({type: "level", probability: p, infer_ms: inferMs / Math.max(infer, 1)});
    });
  } else if (msg.op === "flush") {
    queue = queue.then(() => { if (speaking) finish("manual"); else self.postMessage({type: "misfire", voiced_ms: 0}); });
  } else if (msg.op === "reset") {
    queue = queue.then(() => { resetState(); reset(); preroll = []; });
  }
};
self.postMessage({type: "booted"});
