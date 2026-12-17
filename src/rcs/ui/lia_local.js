// Lia on-device controller: microphone capture, end-of-speech detection,
// speech recognition, progressive speech synthesis with barge-in, and image
// understanding. Everything runs in this browser; Hugging Face only serves the
// pinned model files (no audio, image or text is sent anywhere).
(function () {
  "use strict";
  const CACHES = ["rcs-lia-models-v1", "transformers-cache"];
  let manifestPromise = null, engine = null, engineReady = null, vad = null, vadReady = null;
  let rpcId = 0;
  const pending = new Map();
  const listeners = new Set();
  const state = {enabled: false, device: null, f16: false, profile: null, voice: null, stt: null,
    loads: [], download: {bytes: 0, files: {}}, lastTurn: null, error: null};

  function emit(event) { for (const fn of listeners) { try { fn(event); } catch (e) { /* UI listener */ } } }

  function manifest() {
    if (!manifestPromise) manifestPromise = fetch("/lia_models.json", {credentials: "same-origin"})
      .then(r => { if (!r.ok) throw new Error("manifest_unavailable"); return r.json(); })
      .catch(e => { manifestPromise = null; throw e; });
    return manifestPromise;
  }

  async function capabilities() {
    const caps = {webgpu: false, f16: false, memory_gb: navigator.deviceMemory || null,
      cores: navigator.hardwareConcurrency || null, worklet: !!(window.AudioWorkletNode),
      media: !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia), workers: typeof Worker === "function",
      save_data: !!(navigator.connection && navigator.connection.saveData)};
    try {
      if (navigator.gpu) {
        const adapter = await navigator.gpu.requestAdapter();
        if (adapter) { caps.webgpu = true; caps.f16 = adapter.features.has("shader-f16"); }
      }
    } catch (e) { caps.webgpu = false; }
    const lowMemory = caps.memory_gb !== null && caps.memory_gb < 4;
    caps.profile = !caps.workers || !caps.worklet ? "indisponible"
      : lowMemory || caps.save_data ? "leger"
        : caps.webgpu && (caps.memory_gb === null || caps.memory_gb >= 8) ? "complet" : "standard";
    return caps;
  }

  function estimateMb(models, profile, voiceId, withVision) {
    const stt = models.stt[profile === "leger" ? "light" : "standard"];
    let mb = stt.approx_mb[profile === "complet" ? "webgpu" : "wasm"];
    const voice = findVoice(models, voiceId);
    if (voice && voice.voice) mb += state.f16 ? models.tts.kokoro.approx_mb.fp16 : models.tts.kokoro.approx_mb.fp32;
    else if (voice) mb += voice.mb;
    if (withVision) mb += models.vision.approx_mb;
    return mb;
  }

  function findVoice(models, id) {
    return models.tts.piper.voices.find(v => v.id === id) || models.tts.kokoro.voices.find(v => v.id === id) || null;
  }

  function voices(models, lang, webgpu) {
    const list = models.tts.piper.voices.filter(v => v.lang === lang).map(v => ({...v, engine: "piper"}));
    if (webgpu) list.push(...models.tts.kokoro.voices.filter(v => v.lang === lang).map(v => ({...v, engine: "kokoro"})));
    return list;
  }

  function rpc(op, payload, transfer, onEvent) {
    const id = ++rpcId;
    return new Promise((resolve, reject) => {
      pending.set(id, {resolve, reject, onEvent});
      engine.postMessage({...payload, op, id}, transfer || []);
    });
  }

  function onEngineMessage(event) {
    const msg = event.data || {};
    if (msg.type === "progress") {
      const known = state.download.files[msg.file] || 0;
      if (msg.total && msg.total > known) {
        state.download.bytes += msg.total - known;
        state.download.files[msg.file] = msg.total;
      }
      emit({type: "progress", what: msg.what, file: msg.file, loaded: msg.loaded, total: msg.total});
      return;
    }
    if (msg.type === "audio") { onAudio(msg); return; }
    const entry = pending.get(msg.id);
    if (!entry) return;
    if (msg.type === "token") { if (entry.onEvent) entry.onEvent(msg); return; }
    if (msg.type === "result") {
      pending.delete(msg.id);
      if (msg.ok) entry.resolve(msg.result); else entry.reject(new Error(msg.error));
    }
  }

  function startEngine(models, preferWebgpu) {
    if (engineReady) return engineReady;
    engineReady = new Promise((resolve, reject) => {
      engine = new Worker("/lia_worker.js", {type: "module", name: "lia-engines"});
      const failed = error => { engineReady = null; engine = null; reject(error); };
      engine.onerror = event => failed(new Error(event.message || "worker_failed"));
      engine.onmessage = event => {
        if ((event.data || {}).type !== "booted") return;
        engine.onmessage = onEngineMessage;
        engine.onerror = event => { state.error = event.message || "worker_failed"; emit({type: "error", error: state.error}); };
        rpc("init", {models, device: preferWebgpu ? "webgpu" : "wasm"}).then(info => {
          state.device = info.device; state.f16 = info.f16; resolve(info);
        }, failed);
      };
    });
    return engineReady;
  }

  async function timed(label, promise) {
    const started = performance.now();
    const result = await promise;
    const ms = performance.now() - started;
    state.loads.push({what: label, ms, at: Date.now()});
    emit({type: "loaded", what: label, ms});
    return {...result, wall_ms: ms};
  }

  async function enable(options) {
    const models = await manifest();
    const caps = await capabilities();
    const profile = options.profile || caps.profile;
    if (profile === "indisponible") throw new Error("unsupported_browser");
    state.profile = profile;
    const started = performance.now();
    state.download = {bytes: 0, files: {}};
    await startEngine(models, profile === "complet");
    const results = {};
    results.stt = await timed("stt", rpc("load", {what: "stt",
      profile: options.stt || (profile === "leger" ? "light" : "standard")}));
    state.stt = results.stt.model;
    if (options.voice) results.tts = await setVoice(options.voice);
    if (options.vision) results.vision = await timed("vision", rpc("load", {what: "vision"}));
    state.enabled = true;
    results.total_ms = performance.now() - started;
    results.bytes = state.download.bytes;
    results.device = state.device;
    return results;
  }

  async function setVoice(id) {
    const models = await manifest();
    let voice = findVoice(models, id);
    if (!voice) throw new Error("unknown_voice");
    if (voice.voice && state.device !== "webgpu") {
      // Kokoro needs WebGPU; keep a natural on-device voice of the same language.
      voice = models.tts.piper.voices.find(v => v.lang === voice.lang && v.gender === voice.gender)
        || models.tts.piper.voices.find(v => v.lang === voice.lang);
    }
    const result = await timed("tts", rpc("load", {what: "tts", voice: voice.id}));
    state.voice = voice.id;
    return {...result, voice: voice.id};
  }

  // --- Progressive playback with barge-in ----------------------------------
  let out = null, playback = null, speakSeq = 0;
  const renderers = new Set();
  function outputContext() {
    const C = window.AudioContext || window.webkitAudioContext;
    if (!out || out.state === "closed") out = new C();
    if (out.state === "suspended") out.resume().catch(() => {});
    return out;
  }

  function onAudio(msg) {
    for (const fn of renderers) fn(msg);
    const p = playback;
    if (!p || msg.seq !== p.seq || p.cancelled) return;
    const ctx = p.ctx;
    const buffer = ctx.createBuffer(1, msg.pcm.length, msg.sampleRate);
    buffer.copyToChannel(msg.pcm, 0);
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(p.gain);
    const at = Math.max(ctx.currentTime + 0.03, p.nextTime);
    p.nextTime = at + buffer.duration;
    p.sources.add(source);
    p.chunks.push({index: msg.index, synth_ms: msg.synth_ms, since_start_ms: msg.since_start_ms, seconds: buffer.duration});
    p.spoken.push(msg.text);
    if (!p.started) {
      p.started = true;
      p.firstAudioAt = performance.now() + (at - ctx.currentTime) * 1000;
      setTimeout(() => { if (playback === p && !p.cancelled && p.onStart) p.onStart(p.firstAudioAt); },
        Math.max(0, (at - ctx.currentTime) * 1000));
    }
    if (msg.last) p.lastQueued = true;
    source.onended = () => {
      p.sources.delete(source);
      if (p.lastQueued && !p.sources.size && !p.cancelled) finishPlayback(p, false);
    };
    source.start(at);
  }

  function finishPlayback(p, cancelled) {
    if (p.finished) return;
    p.finished = true;
    if (playback === p) playback = null;
    setStrict(false);
    if (p.onEnd) p.onEnd({cancelled, chunks: p.chunks, first_audio_at: p.firstAudioAt || null,
      spoken: p.spoken.join(" ")});
  }

  function speak(text, options) {
    cancelSpeech();
    const ctx = outputContext();
    const gain = ctx.createGain();
    gain.gain.value = 1;
    gain.connect(ctx.destination);
    const seq = ++speakSeq;
    const p = {seq, ctx, gain, nextTime: 0, sources: new Set(), chunks: [], spoken: [], started: false,
      lastQueued: false, cancelled: false, finished: false, onStart: options.onStart, onEnd: options.onEnd,
      requestedAt: performance.now()};
    playback = p;
    setStrict(true);
    rpc("speak", {text, voice: options.voice || state.voice, speed: options.speed || 1,
      expressiveness: options.expressiveness || 1, seq}).then(result => {
      if (!result.chunks && playback === p) finishPlayback(p, false);
    }, error => {
      if (playback === p) { finishPlayback(p, true); emit({type: "error", error: error.message}); }
    });
    return seq;
  }

  // Whole utterance rendered offline (used by "Écouter la voix" previews and the browser recipe).
  async function render(text, options) {
    const parts = [];
    let sampleRate = 22050;
    const seq = ++speakSeq;
    const collector = msg => { if (msg.seq === seq) { parts.push(msg.pcm); sampleRate = msg.sampleRate; } };
    renderers.add(collector);
    try {
      await rpc("speak", {text, voice: options.voice || state.voice, speed: options.speed || 1,
        expressiveness: options.expressiveness || 1, deterministic: !!options.deterministic, seq});
    } finally { renderers.delete(collector); }
    const total = parts.reduce((n, p) => n + p.length, 0), pcm = new Float32Array(total);
    let at = 0;
    for (const p of parts) { pcm.set(p, at); at += p.length; }
    return {pcm, sampleRate};
  }

  function cancelSpeech() {
    const p = playback;
    if (!p) return false;
    p.cancelled = true;
    if (engine) engine.postMessage({op: "cancel", seq: p.seq, id: ++rpcId});
    for (const s of p.sources) { try { s.onended = null; s.stop(); } catch (e) { /* already stopped */ } }
    p.sources.clear();
    try { p.gain.disconnect(); } catch (e) { /* closed */ }
    finishPlayback(p, true);
    return true;
  }

  function duck(level) {
    const p = playback;
    if (p && !p.cancelled) p.gain.gain.setTargetAtTime(level, p.ctx.currentTime, 0.03);
  }

  // --- Capture and end-of-speech -----------------------------------------
  let capture = null, bargeTimer = null;
  function startVad() {
    if (vadReady) return vadReady;
    vadReady = new Promise((resolve, reject) => {
      vad = new Worker("/lia_vad_worker.js", {type: "module", name: "lia-vad"});
      vad.onerror = event => { vadReady = null; vad = null; reject(new Error(event.message || "vad_failed")); };
      vad.onmessage = event => {
        const msg = event.data || {};
        if (msg.type === "booted") vad.postMessage({op: "init"});
        else if (msg.type === "ready") { vad.onmessage = onVad; resolve(); }
        else if (msg.type === "error") { vadReady = null; reject(new Error(msg.error)); }
      };
    });
    return vadReady;
  }

  function setStrict(strict) { if (vad) vad.postMessage({op: "config", config: {strict: !!strict}}); }

  function onVad(event) {
    const msg = event.data || {};
    const c = capture;
    if (!c) return;
    if (msg.type === "level") { c.vadInferMs = msg.infer_ms; if (c.onLevel) c.onLevel(msg.probability); return; }
    if (msg.type === "speech_start") {
      if (playback && !playback.cancelled) {
        // Possible barge-in: lower Lia at once, stop her if the user keeps talking.
        duck(0.15);
        clearTimeout(bargeTimer);
        bargeTimer = setTimeout(() => {
          if (playback && !playback.cancelled) {
            const spoken = playback.spoken.join(" ");
            cancelSpeech();
            emit({type: "barge_in", spoken});
            if (c.onBargeIn) c.onBargeIn(spoken);
          }
        }, 350);
      }
      c.speechStartAt = performance.now();
      if (c.onSpeechStart) c.onSpeechStart();
      return;
    }
    if (msg.type === "misfire") { clearTimeout(bargeTimer); duck(1); if (c.onMisfire) c.onMisfire(); return; }
    if (msg.type === "speech_end") {
      const now = performance.now();
      if (playback && !playback.cancelled) {
        clearTimeout(bargeTimer);
        if (msg.voiced_ms < 600) {
          // Too short to be an interruption while Lia speaks: most likely echo or noise.
          duck(1);
          emit({type: "echo_ignored", voiced_ms: msg.voiced_ms});
          return;
        }
        // The user talked over Lia (speech already under way when she started): stop her.
        const spoken = playback.spoken.join(" ");
        cancelSpeech();
        emit({type: "barge_in", spoken, late: true});
        if (c.onBargeIn) c.onBargeIn(spoken);
      }
      const endedAt = now - msg.silence_ms;
      const turn = {ended_at: endedAt, detected_at: now, voiced_ms: msg.voiced_ms, audio_s: msg.audio.length / 16000,
        reason: msg.reason, vad_infer_ms: c.vadInferMs || null, vad_tail: msg.vad_tail || []};
      state.lastTurn = turn;
      emit({type: "turn", reason: turn.reason, audio_s: turn.audio_s, voiced_ms: turn.voiced_ms, vad_tail: turn.vad_tail});
      if (c.onSpeechEnd) c.onSpeechEnd(turn);
      rpc("transcribe", {audio: msg.audio, lang: c.lang}, [msg.audio.buffer]).then(result => {
        turn.transcript_at = performance.now();
        turn.transcribe_ms = result.ms;
        turn.raw_text = result.text;
        turn.text = normalizeTranscript(result.text);
        if (capture === c && c.onTranscript) c.onTranscript(turn.text, turn);
      }, error => { if (capture === c && c.onError) c.onError(error); });
    }
  }

  // Demo equipment identifiers are spoken "SIM 4"; Whisper may write "SM-4" or "Sim 4".
  function normalizeTranscript(text) {
    return String(text || "").replace(/\b(?:S\.?\s?I\.?\s?M|S\.?\s?M|Sim|Cim)\s?[-–]?\s?0*(\d{1,3})\b/gi,
      (_, n) => "SIM-" + String(n).padStart(3, "0")).trim();
  }

  async function listen(options) {
    stopListening();
    await startVad();
    const constraints = {audio: {echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1}, video: false};
    const stream = await navigator.mediaDevices.getUserMedia(constraints);
    const C = window.AudioContext || window.webkitAudioContext;
    const ctx = new C({sampleRate: 16000});
    await ctx.audioWorklet.addModule("/lia_capture_worklet.js");
    const source = ctx.createMediaStreamSource(stream);
    const node = new AudioWorkletNode(ctx, "lia-capture");
    const sink = ctx.createGain();
    sink.gain.value = 0;
    source.connect(node).connect(sink).connect(ctx.destination);
    const c = {...options, stream, ctx, node, started: performance.now()};
    node.port.onmessage = event => { if (capture === c) vad.postMessage({op: "frame", samples: event.data}, [event.data.buffer]); };
    vad.postMessage({op: "reset"});
    configure(options);
    await ctx.resume();
    capture = c;
    const track = stream.getAudioTracks()[0];
    const settings = track && track.getSettings ? track.getSettings() : {};
    return {echo_cancellation: settings.echoCancellation !== false, noise_suppression: settings.noiseSuppression !== false,
      sample_rate: ctx.sampleRate};
  }

  function configure(options) {
    if (!vad) return;
    const manual = options.endMs === "manual";
    vad.postMessage({op: "config", config: {manual, endMs: manual ? 0 : Number(options.endMs) || 800,
      strict: !!(playback && !playback.cancelled)}});
    if (capture) Object.assign(capture, options);
  }

  function flush() { if (vad && capture) vad.postMessage({op: "flush"}); }

  function stopListening() {
    clearTimeout(bargeTimer);
    const c = capture;
    capture = null;
    if (!c) return;
    for (const t of c.stream.getTracks()) t.stop();
    try { c.node.port.onmessage = null; c.node.disconnect(); } catch (e) { /* closed */ }
    c.ctx.close().catch(() => {});
    if (vad) vad.postMessage({op: "reset"});
  }

  async function transcribe(audio, lang) {
    const result = await rpc("transcribe", {audio, lang}, [audio.buffer]);
    return {...result, raw_text: result.text, text: normalizeTranscript(result.text)};
  }

  async function describe(blob, options) {
    if (!engineReady) {
      const models = await manifest();
      const caps = await capabilities();
      await startEngine(models, caps.profile === "complet");
    }
    await engineReady;
    if (!state.loads.some(l => l.what === "vision")) await timed("vision", rpc("load", {what: "vision"}));
    return rpc("describe", {image: blob, prompt: options.prompt, max_tokens: options.maxTokens || 160}, [],
      msg => { if (options.onToken) options.onToken(msg.text); });
  }

  async function storage() {
    const result = {cache_mb: null, js_heap_mb: null};
    try {
      let bytes = 0;
      for (const name of CACHES) {
        if (!(await caches.has(name))) continue;
        const cache = await caches.open(name);
        for (const request of await cache.keys()) {
          const response = await cache.match(request);
          const length = Number(response && response.headers.get("content-length"));
          bytes += length || (response ? (await response.clone().arrayBuffer()).byteLength : 0);
        }
      }
      result.cache_mb = bytes / 1048576;
    } catch (e) { result.cache_mb = null; }
    if (performance.memory) result.js_heap_mb = performance.memory.usedJSHeapSize / 1048576;
    return result;
  }

  async function clearCache() {
    stopListening(); cancelSpeech();
    if (engine) { engine.terminate(); engine = null; engineReady = null; }
    for (const name of CACHES) await caches.delete(name);
    state.enabled = false; state.loads = []; state.voice = null;
  }

  window.RCSLiaLocal = Object.freeze({
    manifest, capabilities, enable, setVoice, speak, render, cancelSpeech, listen, configure, flush, stopListening,
    describe, transcribe, storage, clearCache, normalizeTranscript, voices: (models, lang, webgpu) => voices(models, lang, webgpu),
    estimateMb, findVoice, on: fn => { listeners.add(fn); return () => listeners.delete(fn); },
    get state() { return state; }, get speaking() { return !!(playback && !playback.cancelled); },
    get listening() { return !!capture; },
  });
})();
