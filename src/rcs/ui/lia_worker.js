// Lia on-device engines (module worker). Speech recognition (Whisper), speech
// synthesis (Piper; Kokoro on WebGPU) and image understanding (SmolVLM).
// Weights are fetched from Hugging Face at pinned revisions and kept in the
// browser cache; audio, images and text never leave this worker.
const RUNTIME = new URL("/vendor/lia-runtime-1/", self.location.origin).href;
const T = await import(RUNTIME + "transformers.min.js");
const ort = await import(RUNTIME + "ort.min.mjs");
T.env.allowLocalModels = false;

// Every Hugging Face request is forced to the pinned revision, including the
// metadata probes that Transformers.js 4.3.2 issues on "main" without the
// caller's revision. The cache is keyed by pinned URLs, so a warm start is
// answered from this browser without any request to Hugging Face.
const PINS = {};
function pin(input) {
  const url = String(input && input.url || input);
  const m = url.match(/^https:\/\/huggingface\.co\/([^/]+\/[^/]+)\/resolve\/main\//);
  return m && PINS[m[1]] ? url.replace("/resolve/main/", "/resolve/" + PINS[m[1]] + "/") : url;
}
const modelCache = caches.open("transformers-cache");
T.env.useBrowserCache = false;
T.env.useCustomCache = true;
T.env.customCache = {
  match: async key => (await modelCache).match(pin(key)),
  put: async (key, response) => (await modelCache).put(pin(key), response),
};
T.env.fetch = (input, init) => fetch(pin(input), {...(init || {}), credentials: "omit", referrerPolicy: "no-referrer"});
T.env.backends.onnx.wasm.wasmPaths = RUNTIME;
T.env.backends.onnx.wasm.numThreads = 1;
ort.env.wasm.wasmPaths = RUNTIME;
ort.env.wasm.numThreads = 1;

let models = null, device = "wasm", hasF16 = false;
const engines = {};
const cancelled = new Set();
const now = () => performance.now();
const post = (msg, transfer) => self.postMessage(msg, transfer || []);

function progress(what) {
  return info => {
    if (info && info.status === "progress")
      post({type: "progress", what, file: info.file, loaded: info.loaded || 0, total: info.total || 0});
  };
}

// Cached download with progress for files outside Transformers.js (Piper voices).
async function cachedBytes(url, what, sha256) {
  const cache = await caches.open("rcs-lia-models-v1");
  let response = await cache.match(url);
  let fromCache = !!response;
  if (!response) {
    const live = await fetch(url, {credentials: "omit", referrerPolicy: "no-referrer"});
    if (!live.ok) throw new Error("download_failed " + live.status);
    const total = Number(live.headers.get("content-length")) || 0;
    const reader = live.body.getReader(), parts = [];
    let loaded = 0;
    for (;;) {
      const {done, value} = await reader.read();
      if (done) break;
      parts.push(value); loaded += value.length;
      post({type: "progress", what, file: url.split("/").pop(), loaded, total});
    }
    const blob = new Blob(parts);
    if (sha256) {
      const digest = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", await blob.arrayBuffer())))
        .map(b => b.toString(16).padStart(2, "0")).join("");
      if (digest !== sha256) throw new Error("integrity_mismatch");
    }
    await cache.put(url, new Response(blob));
    response = await cache.match(url);
  }
  return {bytes: new Uint8Array(await response.arrayBuffer()), fromCache};
}

// --- Phonemes (eSpeak-NG via piper-phonemize WASM) -------------------------
let phonemizerReady = null;
async function phonemize(text, voice) {
  if (!phonemizerReady) {
    phonemizerReady = (async () => {
      await import(RUNTIME + "piper_phonemize.js");
      return true;
    })();
  }
  await phonemizerReady;
  let out = null;
  const module = await self.createPiperPhonemize({
    print: line => { out = JSON.parse(line); }, printErr: () => {}, locateFile: file => RUNTIME + file,
  });
  module.callMain(["-l", voice, "--input", JSON.stringify([{text}]), "--espeak_data", "/espeak-ng-data"]);
  if (!out) throw new Error("phonemize_failed");
  return out;
}

// --- Speech recognition ----------------------------------------------------
async function loadStt(profile) {
  const spec = models.stt[profile === "light" ? "light" : "standard"];
  const key = "stt:" + spec.repo + ":" + device;
  if (engines.stt && engines.stt.key === key) return {cached: true};
  const started = now();
  const options = {revision: spec.revision, progress_callback: progress("stt")};
  let pipe;
  try {
    pipe = await T.pipeline("automatic-speech-recognition", spec.repo,
      {...options, device, dtype: device === "webgpu" ? spec.webgpu_dtype : spec.wasm_dtype});
  } catch (error) {
    if (device !== "webgpu") throw error;
    pipe = await T.pipeline("automatic-speech-recognition", spec.repo, {...options, device: "wasm", dtype: spec.wasm_dtype});
  }
  const loaded = now();
  // Warm-up on one second of silence: the first inference compiles kernels.
  await pipe(new Float32Array(16000), {language: "french", task: "transcribe", max_new_tokens: 2});
  engines.stt = {key, pipe, model: spec.repo};
  return {ms: now() - started, warmup_ms: now() - loaded, model: spec.repo, device};
}

async function transcribe(audio, lang) {
  if (!engines.stt) throw new Error("stt_not_loaded");
  const started = now();
  const result = await engines.stt.pipe(audio, {language: lang === "en" ? "english" : "french", task: "transcribe",
    chunk_length_s: 30, stride_length_s: 5});
  return {text: String(result.text || "").trim(), ms: now() - started, audio_s: audio.length / 16000};
}

// --- Speech synthesis ------------------------------------------------------
function voiceSpec(id) {
  return models.tts.piper.voices.find(v => v.id === id) || models.tts.kokoro.voices.find(v => v.id === id);
}

async function loadVoice(id) {
  const spec = voiceSpec(id);
  if (!spec) throw new Error("unknown_voice");
  const started = now();
  if (spec.voice) { // Kokoro (WebGPU only)
    if (device !== "webgpu") throw new Error("kokoro_requires_webgpu");
    const k = models.tts.kokoro;
    if (!engines.kokoro) {
      const dtype = hasF16 ? k.webgpu_dtype_f16 : k.webgpu_dtype;
      engines.kokoro = {
        model: await T.StyleTextToSpeech2Model.from_pretrained(k.repo, {revision: k.revision, dtype, device: "webgpu",
          progress_callback: progress("tts")}),
        tokenizer: await T.AutoTokenizer.from_pretrained(k.repo, {revision: k.revision}), voices: {},
      };
    }
    if (!engines.kokoro.voices[spec.voice]) {
      const url = models.hub + k.repo + "/resolve/" + k.revision + "/voices/" + spec.voice + ".bin";
      engines.kokoro.voices[spec.voice] = new Float32Array((await cachedBytes(url, "tts")).bytes.buffer);
    }
    return {ms: now() - started, engine: "kokoro"};
  }
  const p = models.tts.piper;
  engines.piper = engines.piper || {};
  if (!engines.piper[spec.path]) {
    const base = models.hub + p.repo + "/resolve/" + p.revision + "/" + spec.path;
    const config = JSON.parse(new TextDecoder().decode((await cachedBytes(base + ".onnx.json", "tts")).bytes));
    const {bytes} = await cachedBytes(base + ".onnx", "tts", spec.sha256);
    const session = await ort.InferenceSession.create(bytes, {executionProviders: ["wasm"]});
    engines.piper[spec.path] = {config, session};
  }
  return {ms: now() - started, engine: "piper"};
}

function speakable(text, lang) {
  let s = String(text || "")
    .replace(/```[\s\S]*?```/g, " ").replace(/[*_#>`|]/g, " ").replace(/\[(.*?)\]\((.*?)\)/g, "$1")
    .replace(/\bSIM-0*(\d+)\b/gi, (_, n) => "SIM " + n).replace(/\s+/g, " ").trim();
  if (lang === "fr") s = s.replace(/\b(\d+)\s?%/g, "$1 pour cent");
  return s;
}

function sentences(text) {
  const parts = text.match(/[^.!?;:…\n]+[.!?;:…]*/g) || [];
  const out = [];
  for (const raw of parts) {
    const p = raw.trim();
    if (!p) continue;
    if (out.length && (out[out.length - 1].length < 24 || p.length < 8)) out[out.length - 1] += " " + p;
    else out.push(p);
  }
  return out.flatMap(p => p.length <= 220 ? [p] : p.match(/.{1,200}(\s|$)/g).map(x => x.trim()));
}

async function synthOne(spec, text, speed, expressiveness) {
  if (spec.voice) {
    const k = engines.kokoro;
    const ph = await phonemize(text, spec.voice.startsWith("b") ? "en-gb" : "en-us");
    const phonemes = ph.phonemes.join("").replace(/([.!?;:,])(?=\S)/g, "$1 ");
    const {input_ids} = k.tokenizer(phonemes, {truncation: true});
    const n = Math.min(Math.max(input_ids.dims.at(-1) - 2, 0), 509);
    const style = k.voices[spec.voice].slice(n * 256, (n + 1) * 256);
    const {waveform} = await k.model({input_ids, style: new T.Tensor("float32", style, [1, 256]),
      speed: new T.Tensor("float32", [speed], [1])});
    return {pcm: new Float32Array(waveform.data), sampleRate: 24000};
  }
  const {config, session} = engines.piper[spec.path];
  const ids = (await phonemize(text, config.espeak.voice)).phoneme_ids;
  const inf = config.inference;
  const feeds = {
    input: new ort.Tensor("int64", BigInt64Array.from(ids.map(BigInt)), [1, ids.length]),
    input_lengths: new ort.Tensor("int64", BigInt64Array.from([BigInt(ids.length)]), [1]),
    scales: new ort.Tensor("float32", Float32Array.from([inf.noise_scale * expressiveness, inf.length_scale / speed,
      inf.noise_w * expressiveness]), [3]),
  };
  if (spec.speaker !== undefined) feeds.sid = new ort.Tensor("int64", BigInt64Array.from([BigInt(spec.speaker)]), [1]);
  const output = await session.run(feeds);
  return {pcm: new Float32Array(output.output.data), sampleRate: config.audio.sample_rate};
}

async function speak(id, msg) {
  const spec = voiceSpec(msg.voice);
  await loadVoice(msg.voice);
  const speed = Math.min(1.6, Math.max(0.6, Number(msg.speed) || 1));
  // deterministic: noise scales at 0, so the same text always gives the same audio
  // (offline renders for reproducible tests only; live speech keeps the 0.4-1.6 range).
  const expressiveness = msg.deterministic ? 0 : Math.min(1.6, Math.max(0.4, Number(msg.expressiveness) || 1));
  const parts = sentences(speakable(msg.text, spec.lang));
  let index = 0;
  const started = now();
  for (const part of parts) {
    if (cancelled.has(msg.seq)) break;
    const t = now();
    const {pcm, sampleRate} = await synthOne(spec, part, speed, expressiveness);
    if (cancelled.has(msg.seq)) break;
    post({type: "audio", id, seq: msg.seq, index, text: part, pcm, sampleRate, synth_ms: now() - t,
      since_start_ms: now() - started, last: index === parts.length - 1}, [pcm.buffer]);
    index++;
  }
  cancelled.delete(msg.seq);
  return {chunks: index, ms: now() - started};
}

// --- Image understanding ---------------------------------------------------
async function loadVision() {
  if (engines.vision) return {cached: true};
  const v = models.vision, started = now();
  const options = {revision: v.revision, progress_callback: progress("vision")};
  const processor = await T.AutoProcessor.from_pretrained(v.repo, options);
  let model;
  try {
    model = await T.AutoModelForVision2Seq.from_pretrained(v.repo, {...options, dtype: v.dtype, device});
  } catch (error) {
    if (device !== "webgpu") throw error;
    model = await T.AutoModelForVision2Seq.from_pretrained(v.repo, {...options, dtype: v.dtype, device: "wasm"});
  }
  engines.vision = {processor, model};
  return {ms: now() - started};
}

async function describe(id, msg) {
  await loadVision();
  const {processor, model} = engines.vision;
  const started = now();
  const image = await T.RawImage.fromBlob(msg.image);
  const messages = [{role: "user", content: [{type: "image"}, {type: "text", text: msg.prompt}]}];
  const prompt = processor.apply_chat_template(messages, {add_generation_prompt: true});
  const inputs = await processor(prompt, [image], {do_image_splitting: false});
  let first = null, text = "";
  const streamer = new T.TextStreamer(processor.tokenizer, {skip_prompt: true, skip_special_tokens: true,
    callback_function: token => {
      if (first === null) first = now() - started;
      text += token;
      post({type: "token", id, text: token});
    }});
  await model.generate({...inputs, max_new_tokens: Math.min(256, Number(msg.max_tokens) || 160), do_sample: false,
    repetition_penalty: 1.2, no_repeat_ngram_size: 3, streamer});
  return {text: text.trim(), first_token_ms: first, ms: now() - started};
}

// --- Dispatcher -------------------------------------------------------------
self.onmessage = async event => {
  const msg = event.data || {}, id = msg.id;
  try {
    let result;
    if (msg.op === "init") {
      models = msg.models;
      for (const spec of [models.stt.standard, models.stt.light, models.tts.kokoro, models.vision]) PINS[spec.repo] = spec.revision;
      if (msg.device === "webgpu" && self.navigator.gpu) {
        const adapter = await self.navigator.gpu.requestAdapter();
        if (adapter) { device = "webgpu"; hasF16 = adapter.features.has("shader-f16"); }
      }
      result = {device, f16: hasF16};
    } else if (msg.op === "load") {
      result = msg.what === "stt" ? await loadStt(msg.profile)
        : msg.what === "tts" ? await loadVoice(msg.voice)
          : msg.what === "vision" ? await loadVision() : null;
      if (result === null) throw new Error("unknown_engine");
    } else if (msg.op === "transcribe") {
      result = await transcribe(msg.audio, msg.lang);
    } else if (msg.op === "speak") {
      result = await speak(id, msg);
    } else if (msg.op === "cancel") {
      cancelled.add(msg.seq);
      result = {cancelled: msg.seq};
    } else if (msg.op === "describe") {
      result = await describe(id, msg);
    } else {
      throw new Error("unknown_op");
    }
    post({type: "result", id, ok: true, result});
  } catch (error) {
    post({type: "result", id, ok: false, error: String(error && error.message || error).slice(0, 300)});
  }
};
post({type: "booted"});
