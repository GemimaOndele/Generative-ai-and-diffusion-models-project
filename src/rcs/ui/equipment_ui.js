/* Shared equipment view. No external data transfers; every series is synthetic. */
(function(){
"use strict";
const E=(tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n};
const A=(n,...x)=>{n.append(...x);return n};
const B=(text,fn)=>{const b=E("button",text,"secondary");b.type="button";b.addEventListener("click",fn);return b};
const labels={green:"Vert — normal simulé",orange:"Orange — vigilance simulée",red:"Rouge — critique simulé",gray:"Gris — donnée absente"};
function graph(events){
 const ns="http://www.w3.org/2000/svg",s=document.createElementNS(ns,"svg");s.setAttribute("viewBox","0 0 640 180");s.setAttribute("role","img");s.setAttribute("aria-label","Flux par machine — indice synthétique");s.classList.add("chart");
 const draw=(tag,attrs,text)=>{const n=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);if(text)n.textContent=text;s.append(n)};
 for(const v of [0,25,50,75,100]){const y=152-v*1.35;draw("line",{x1:40,y1:y,x2:610,y2:y,stroke:"currentColor",opacity:".17"});draw("text",{x:30,y:y+4,"text-anchor":"end","font-size":14,fill:"currentColor"},String(v))}
 let prev=null;events.forEach((e,i)=>{const x=40+i*570/7;draw("text",{x,y:169,"text-anchor":"middle","font-size":14,fill:"currentColor"},String(e.sequence+1));if(e.value==null){prev=null;return}const y=152-e.value*1.35;if(prev)draw("line",{x1:prev[0],y1:prev[1],x2:x,y2:y,stroke:"#66ada4","stroke-width":3});draw("circle",{cx:x,cy:y,r:4,fill:"#66ada4"});prev=[x,y]});return s;
}
function fleetDistribution(devices){
 const figure=E("figure",null,"operation-chart fleet-distribution");
 const caption=E("figcaption","État du parc — rejeu");
 const note=E("p","Équipements visibles au dernier point simulé · aucune disponibilité réelle mesurée.");
 const states=[["green","Normal","#65b99c"],["orange","Vigilance","#e9b86a"],["red","Critique","#d6868b"],["gray","Sans données","#8b9aaa"]];
 figure.append(caption,note);
 if(!devices.length){figure.append(E("p","ND — aucun équipement visible."));return figure;}
 const ns="http://www.w3.org/2000/svg",svg=document.createElementNS(ns,"svg");svg.setAttribute("viewBox","0 0 320 155");svg.setAttribute("aria-hidden","true");
 const draw=(tag,attrs,text)=>{const n=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,v));if(text!=null)n.textContent=text;svg.append(n);};
 const legend=E("ul",null,"chart-legend");
 states.forEach(([state,label,color],i)=>{
  const count=devices.filter(d=>d.status===state).length,y=12+i*36;
  draw("rect",{x:112,y,width:186,height:20,rx:4,fill:"#344754"});
  if(count)draw("rect",{x:112,y,width:186*count/devices.length,height:20,rx:4,fill:color});
  draw("text",{x:4,y:y+14,"font-size":11,fill:"currentColor"},label);
  draw("text",{x:309,y:y+14,"font-size":11,"text-anchor":"end",fill:"currentColor"},String(count));
  const li=E("li"),dot=document.createElementNS(ns,"svg");dot.setAttribute("viewBox","0 0 12 12");dot.setAttribute("aria-hidden","true");
  const circle=document.createElementNS(ns,"circle");Object.entries({cx:6,cy:6,r:5,fill:color}).forEach(([k,v])=>circle.setAttribute(k,v));dot.append(circle);li.append(dot,document.createTextNode(label),E("strong",String(count)));legend.append(li);
 });
 figure.append(svg,legend);return figure;
}
function syntheticSound(index){const C=window.AudioContext||window.webkitAudioContext;if(!C)return;const ctx=new C();ctx.resume().then(()=>{const osc=ctx.createOscillator(),gain=ctx.createGain();osc.type="sine";osc.frequency.value=180+index*25;gain.gain.setValueAtTime(.055,ctx.currentTime);gain.gain.exponentialRampToValueAtTime(.001,ctx.currentTime+.65);osc.connect(gain).connect(ctx.destination);osc.start();osc.stop(ctx.currentTime+.7);osc.onended=()=>ctx.close()}).catch(()=>ctx.close())}
function replayAlerts() {
 const patterns = {orange: [520, 620], red: [720, 880, 720, 880], gray: [260, 195], green: [350, 470]};
 const volume = E("input");
 volume.id = "replay-alert-volume";
 volume.type = "range";
 volume.min = "0";
 volume.max = "100";
 volume.value = "60";
 const volumeLabel = E("label", "Volume des sons de simulation");
 volumeLabel.htmlFor = volume.id;
 let audio = null;
 const message = E("p", "Les sons du rejeu sont désactivés.", "muted");
 message.setAttribute("role", "status");
 const button = B("Activer les sons de simulation", async () => {
  if (audio) {
   close();
   message.textContent = "Les sons du rejeu sont désactivés.";
   return;
  }
  const Audio = window.AudioContext || window.webkitAudioContext;
  if (!Audio) {
   message.textContent = "Ce navigateur ne permet pas la lecture des sons de simulation.";
   return;
  }
  button.disabled = true;
  try {
   audio = new Audio();
   await audio.resume();
   if (!audio) return;
   button.textContent = "Désactiver les sons de simulation";
   button.setAttribute("aria-pressed", "true");
   message.textContent = "Sons activés pour les changements d’état du rejeu.";
  } catch {
   close();
   message.textContent = "La lecture audio est indisponible.";
  } finally { button.disabled = false; }
 });
 button.setAttribute("aria-pressed", "false");
 const notice = E("p", "Aucun changement d’état sur ce rejeu.", "replay-alert-latest");
 notice.setAttribute("role", "status");

 function close() {
  const active = audio;
  audio = null;
  if (active) active.close().catch(() => {});
  button.textContent = "Activer les sons de simulation";
  button.setAttribute("aria-pressed", "false");
 }

 function signal(state) {
  if (audio?.state !== "running" || document.visibilityState === "hidden") return;
  const frequencies = patterns[state];
  if (!frequencies) return;
  const level = Number(volume.value) / 100;
  if (!level) return;
  const start = audio.currentTime + 0.02;
  frequencies.forEach((frequency, index) => {
   const at = start + index * 0.19;
   const osc = audio.createOscillator(), gain = audio.createGain();
   osc.frequency.value = frequency;
   gain.gain.setValueAtTime(0.001, at);
   const peak = Math.max(0.002, level * (state === "red" ? 0.24 : state === "orange" ? 0.16 : 0.10));
   gain.gain.exponentialRampToValueAtTime(peak, at + 0.02);
   gain.gain.exponentialRampToValueAtTime(0.001, at + 0.13);
   osc.connect(gain).connect(audio.destination);
   osc.start(at);
   osc.stop(at + 0.14);
   osc.onended = () => { osc.disconnect(); gain.disconnect(); };
  });
 }

 return {
  view: A(E("details", null, "replay-alerts"), E("summary", "Alertes locales du rejeu"),
   notice, button, message, A(E("div", null, "replay-volume"), volumeLabel, volume)),
  notify(device, row, visible) {
   notice.textContent = device.family + " · point " + (row.sequence + 1) + " · " + labels[device.status];
   notice.dataset.health = device.status;
   notice.classList.remove("replay-alert-pulse");
   requestAnimationFrame(() => { if (notice.isConnected) notice.classList.add("replay-alert-pulse"); });
   if (visible) signal(device.status);
  },
  reset() {
   notice.textContent = "Aucun changement d’état sur ce rejeu.";
   delete notice.dataset.health;
  },
  close
 };
}

function externalLink(label, href) {
 const link = E("a", label);
 link.href = href;
 link.target = "_blank";
 link.rel = "noopener noreferrer";
 return link;
}

function waveform(player) {
 const canvas = E("canvas", null, "audio-waveform");
 canvas.width = 480;
 canvas.height = 84;
 canvas.setAttribute("role", "img");
 canvas.setAttribute("aria-label", "Forme d’onde de la piste documentaire");
 const status = E("span", "Piste de la vidéo · en attente de lecture", "muted");
 const surface = canvas.getContext("2d");
 let context, analyser, frame, samples, running = false, disposed = false;

 function draw(active) {
  surface.fillStyle = "#101820";
  surface.fillRect(0, 0, canvas.width, canvas.height);
  surface.strokeStyle = active ? "#82bdb4" : "#516575";
  surface.lineWidth = 2;
  surface.beginPath();
  const center = canvas.height / 2;
  if (active) analyser.getByteTimeDomainData(samples);
  for (let x = 0; x < canvas.width; x++) {
   const sample = active ? samples[Math.floor(x * samples.length / canvas.width)] : 128;
   const y = center + (sample - 128) * center / 128;
   if (x === 0) surface.moveTo(x, y); else surface.lineTo(x, y);
  }
  surface.stroke();
 }

 function stop() {
  running = false;
  cancelAnimationFrame(frame);
  draw(false);
 }

 function tick() {
  if (!running || disposed) return;
  draw(true);
  frame = requestAnimationFrame(tick);
 }

 function start() {
  if (!analyser || player.paused || running || disposed) return;
  running = true;
  tick();
 }
 player.addEventListener("playing", start);
 player.addEventListener("pause", stop);
 player.addEventListener("ended", stop);
 const enable = B("Activer la forme d’onde", async () => {
  const Audio = window.AudioContext || window.webkitAudioContext;
  if (!Audio) {
   status.textContent = "Forme d’onde indisponible sur ce navigateur.";
   return;
  }
  enable.disabled = true;
  try {
   if (!context) {
    context = new Audio();
    analyser = context.createAnalyser();
    analyser.fftSize = 512;
    samples = new Uint8Array(analyser.fftSize);
    const source = context.createMediaElementSource(player);
    source.connect(analyser);
    analyser.connect(context.destination);
   }
   await context.resume();
   if (disposed) return;
   status.textContent = "Amplitude de la piste documentaire pendant la lecture.";
   enable.hidden = true;
   start();
  } catch {
   if (!disposed) {
    status.textContent = "Forme d’onde indisponible. La piste reste dans la vidéo.";
    enable.disabled = false;
   }
  }
 });
 draw(false);
 return {
  view: A(E("div", null, "audio-instrument"), E("strong", "Piste documentaire"), canvas, enable, status),
  close: () => { disposed = true; stop(); if (context) context.close().catch(() => {}); }
 };
}

function media(root, audioScope, device, openAudioLibrary) {
 audioScope.replaceChildren();
 audioScope.hidden = true;
 const disposers = [];
 const references = device.documentary_media || [];
 const p = device.documentary_photo;
 root.replaceChildren(A(E("div", null, "instrument-heading"),
  E("h3", "Médias documentaires"), E("span", "Sources hors du parc fictif", "muted")));
 for (const reference of references) {
  const video = E("video");
  video.dataset.monitorVideo = reference.id;
  video.controls = true;
  video.preload = "metadata";
  video.playsInline = true;
  video.src = reference.path;
  video.volume = .5;
  video.setAttribute("aria-label", "Vidéo documentaire " + reference.id);
  const caption = E("p", reference.nature, "muted");
  video.addEventListener("error", () => { caption.textContent = "Vidéo indisponible dans ce navigateur."; });
  const canvas = E("canvas");
  canvas.hidden = true;
  canvas.setAttribute("aria-label", "Image documentaire extraite du média " + reference.id);
  const snap = B("Extraire une image", () => {
   if (video.readyState < 2) {
    caption.textContent = "Lancez la vidéo pour en extraire une image.";
    return;
   }
   canvas.width = video.videoWidth;
   canvas.height = video.videoHeight;
   canvas.getContext("2d").drawImage(video, 0, 0);
   canvas.hidden = false;
   caption.textContent = "Image extraite à " + video.currentTime.toFixed(2) + " s · " + reference.nature;
  });
  const view = A(E("div", null, "documentary-video"), video, caption,
   A(E("div", null, "media-links"),
    A(E("details", null, "media-credits"), E("summary", "Source et droits"), externalLink(reference.license, reference.source)), snap), canvas);
  disposers.push(() => { video.pause(); video.removeAttribute("src"); video.load(); });
  if (reference.type === "video_audio") {
   const audio = waveform(video);
   audioScope.append(audio.view);
   audioScope.hidden = false;
   disposers.push(audio.close);
  }
  root.append(view);
 }
 if (p) {
  const image = E("img", null, "equipment-photo");
  image.src = p.path;
  image.alt = p.title;
  image.loading = "lazy";
  const label = A(E("figcaption"), E("strong", p.title),
   A(E("details", null, "media-credits"), E("summary", "Photo et droits"), externalLink(p.author + " · " + p.license, p.source)));
  root.append(A(E("figure", null, references.length ? "documentary-photo companion-photo" : "documentary-photo"), image, label));
 }
 if (!references.length) root.append(E("p", "Vidéo documentaire indisponible pour cette vue.", "muted"));
 const audioNote = E("div", null, "audio-reference");
 audioNote.append(E("strong", "Audio de référence"));
 if (!references.some(reference => reference.type === "video_audio"))
  audioNote.append(E("p", "Aucune piste sonore de cette famille n’est disponible.", "muted"));
 if (openAudioLibrary) audioNote.append(B("Écouter les enregistrements industriels MIMII", openAudioLibrary));
 audioNote.append(A(E("details"), E("summary", "Son de test de l’interface"),
  E("p", "Tonalité synthétique indépendante des machines et des vidéos.", "muted"),
  B("Écouter le signal de test", () => syntheticSound(Number(device.id.slice(-2))))));
 root.append(audioNote);
 return () => { for (const dispose of disposers) dispose(); };
}

function loginScene() {
 const video = document.getElementById("login-scene-video");
 if (!video) return;
 const motion = matchMedia("(prefers-reduced-motion: reduce)");
 function sync() {
  const running = !document.body.classList.contains("signed-in") && !motion.matches &&
   document.visibilityState === "visible";
  if (!running) { video.pause(); return; }
  if (!video.hasAttribute("src")) video.src = video.dataset.src;
  video.play().catch(() => {});
 }
 new MutationObserver(sync).observe(document.body, {attributes:true, attributeFilter:["class"]});
 motion.addEventListener("change", sync);
 document.addEventListener("visibilitychange", sync);
 sync();
}
loginScene();

window.mountRoboCareChat=function(opts={}){
 let current=null, closed=false, chatEpoch=0;
 const chat = E("section", null, "maintenance-chat");
 const history = E("div", null, "maintenance-chat-log");
 chat.id = "maintenance-assistant";
 chat.classList.add("chat-collapsed");
 const toggle = open => {
  if (!open) stopSpeech();
  chat.classList.toggle("chat-collapsed", !open);
  chatToggle.setAttribute("aria-expanded", String(open));
 };
 const chatToggle = B("RoboCare AI", () => toggle(chat.classList.contains("chat-collapsed")));
 chatToggle.className = "assistant-launcher";
 chatToggle.setAttribute("aria-expanded", "false");
 chatToggle.setAttribute("aria-controls", "maintenance-assistant");
 history.setAttribute("role", "log");
 history.setAttribute("aria-label", "Conversation RoboCare AI");
 history.setAttribute("aria-live", "polite");
 const input = E("input");
 input.maxLength = 240;
 input.placeholder = "Écrivez votre message";
 input.setAttribute("aria-label", "Message à RoboCare AI");
 const language = E("select");
 language.setAttribute("aria-label", "Langue de RoboCare AI");
 for (const [tag, label] of [["fr-FR","Français"],["en-US","English"]]) {
  const option = E("option", label);
  option.value = tag;
  language.append(option);
 }
 language.value = "fr-FR";
 const voiceNotice = E("p", "", "assistant-mode");
 voiceNotice.setAttribute("role", "status");
 let dictation = null, lastReply = null, speechPlaying = false, live=false, voiceEpoch=0;
 const setVoiceButton=()=>{voice.textContent=live?"◼ Arrêter la conversation":"◉ Conversation vocale";voice.setAttribute("aria-pressed",String(live));};
 function stopLive(){
  live=false;voiceEpoch++;setVoiceButton();
  if(dictation){const r=dictation;dictation=null;r.abort();}
  if(speechPlaying)window.speechSynthesis?.cancel();
  speechPlaying=false;
 }
 const voice=B("◉ Conversation vocale",async()=>{
  if(live){stopLive();voiceNotice.textContent="Conversation vocale arrêtée.";return;}
  if(pending||dictation||record.disabled)return;
  live=true;voiceEpoch++;setVoiceButton();await beginRecognition(true);
 });
 voice.setAttribute("aria-pressed","false");
 function speakReply(reply,onDone){
  const synth=window.speechSynthesis,Voice=window.SpeechSynthesisUtterance;
  const localVoice=synth?.getVoices().find(v=>v.localService&&v.lang.toLowerCase().startsWith(reply.language.toLowerCase().slice(0,2)));
  if(!Voice||!localVoice){voiceNotice.textContent="Voix locale indisponible. Réponse accessible à l’écran.";return false;}
  if(speechPlaying)synth.cancel();
  const reading=new Voice(reply.text);reading.voice=localVoice;reading.lang=reply.language;
  reading.onend=()=>{speechPlaying=false;onDone?.();};
  reading.onerror=()=>{speechPlaying=false;stopLive();voiceNotice.textContent="Lecture interrompue.";};
  speechPlaying=true;synth.speak(reading);return true;
 }
 function stopSpeech() {
  stopLive();
  dictation?.abort();
  dictation = null;
  record.textContent = "Dicter";
  if (speechPlaying) window.speechSynthesis?.cancel();
  speechPlaying = false;
 }
 const listen = B("Lire la réponse", () => {
  const speech = window.speechSynthesis;
  const Voice = window.SpeechSynthesisUtterance;
  if (!lastReply || !speech || !Voice) {
   voiceNotice.textContent = "Aucune réponse à lire ou lecture indisponible.";
   return;
  }
  const voice = speech.getVoices().find(entry => entry.localService &&
   entry.lang.toLowerCase().startsWith(lastReply.language.toLowerCase().slice(0, 2)));
  if (!voice) {
   voiceNotice.textContent = "Aucune voix locale disponible pour cette langue.";
   return;
  }
  if (speechPlaying) speech.cancel();
  const reading = new Voice(lastReply.text);
  reading.voice = voice;
  reading.lang = lastReply.language;
  reading.onend = reading.onerror = () => { speechPlaying = false; };
  speechPlaying = true;
  speech.speak(reading);
 });
 const record = B("Dicter", async () => {
  if(live)stopLive();
  if(dictation){dictation.stop();return;}
  await beginRecognition(false);
 });
 async function beginRecognition(conversation){
  if(closed||pending||dictation||record.disabled)return;
  const cycle=voiceEpoch;
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition || !("processLocally" in Recognition.prototype) || !Recognition.available) {
   stopLive();voiceNotice.textContent = "Reconnaissance locale indisponible sur ce navigateur. Saisissez votre message au clavier.";
   return;
  }
  const stamp = chatEpoch;
  const lang = language.value;
  record.disabled = true;
  try {
   const available = await Recognition.available({langs:[lang],processLocally:true});
   if (closed || stamp !== chatEpoch || cycle!==voiceEpoch || chat.classList.contains("chat-collapsed") || (conversation&&!live)) return;
   if (available !== "available") {
    stopLive();voiceNotice.textContent = "Pack de reconnaissance locale indisponible pour cette langue.";
    return;
   }
   const recognizer = new Recognition();
   recognizer.processLocally = true;
   recognizer.lang = lang;
   let captured="";
   recognizer.onresult = event => {
    if (!closed && stamp === chatEpoch && cycle===voiceEpoch && dictation === recognizer){captured=event.results[0][0].transcript.slice(0,input.maxLength);input.value=captured;}
   };
   recognizer.onerror = () => {
    if (!closed && stamp === chatEpoch && dictation === recognizer)
     {stopLive();voiceNotice.textContent = "Dictée interrompue. Vérifiez le microphone ou utilisez le clavier.";}
   };
   recognizer.onend = () => {
    if (dictation !== recognizer) return;
    dictation = null;
    record.textContent = "Dicter";
    if(conversation&&live&&cycle===voiceEpoch){if(captured.trim())ask(captured);else{stopLive();voiceNotice.textContent="Aucune parole reconnue. Relancez la conversation.";}}
    else if(input.value)voiceNotice.textContent="Relisez le texte avant de l’envoyer.";
   };
   dictation = recognizer;
   recognizer.start();
   record.textContent = "Arrêter la dictée";
   voiceNotice.textContent = conversation?"Conversation : écoute locale en cours.":"Dictée locale en cours.";
  } catch {
   dictation = null;
   stopLive();voiceNotice.textContent = "Le navigateur n’a pas autorisé la dictée locale.";
  } finally { record.disabled = false; }
 }
 record.hidden = false;
 record.setAttribute("aria-label","Dicter");record.textContent="🎙 Dicter";
 const voiceControls = A(E("div", null, "assistant-voix"), language, record, voice, listen);
 const busyNote = E("p", "", "assistant-mode");
 busyNote.setAttribute("role", "status");
 const serverLabel = opts.initialState === "starting" ? "Moteur serveur en démarrage" :
  opts.configured ? "Modèle serveur" : "Modèle serveur indisponible";
 const modelMode = E("span", serverLabel, "assistant-mode");
 let localModel = null, localLanguage = null, loadingModel = null;
 const enableLocal = B("Utiliser l’IA de cet appareil", async () => {
  if (closed || loadingModel) return;
  const tag = language.value.slice(0, 2);
  const expected = [{type:"text", languages:[tag]}];
  const controller = new AbortController();
  loadingModel = controller;
  enableLocal.disabled = true;
  try {
   const constraints = {expectedInputs:expected, expectedOutputs:expected};
   if (await window.LanguageModel.availability(constraints) === "unavailable") {
    voiceNotice.textContent = "Le modèle local est indisponible sur cet appareil ou dans cette langue.";
    return;
   }
   if (closed || controller.signal.aborted) return;
   voiceNotice.textContent = "Préparation du modèle sur cet appareil…";
   const model = await window.LanguageModel.create({...constraints, signal:controller.signal,
    initialPrompts:[{role:"system",content:tag === "fr" ?
     "Tu es RoboCare AI. Aide à comprendre l’interface et les états disponibles. Signale les données absentes. Aucune consigne clinique, de réparation ou de réglage." :
     "You are RoboCare AI. Explain the workspace and available equipment status. Identify missing data. Give no clinical advice, repair instructions or device settings."}]});
   if (closed || controller.signal.aborted) { model.destroy(); return; }
   localModel?.destroy();
   localModel = model;
   localLanguage = tag;
   modelMode.textContent = "Gemini Nano · sur cet appareil";
   voiceNotice.textContent = "Modèle local prêt.";
  } catch {
   if (!closed && !controller.signal.aborted) voiceNotice.textContent = "Activation du modèle local impossible sur cet appareil.";
  } finally { loadingModel = null; enableLocal.disabled = false; }
 });
 enableLocal.hidden = !window.LanguageModel?.create;
 const clearLocal = () => {
  loadingModel?.abort();
  localModel?.destroy();
  localModel = null;
  modelMode.textContent = serverLabel;
 };
 language.addEventListener("change", ()=>{stopSpeech();clearLocal();});
 const exchanges = [];
 let pending = false;
 const send = B("Envoyer", () => {if(live)stopLive();ask(input.value);});
 const composer = A(E("form", null, "assistant-composer"), input, send);
 composer.hidden = false;
 composer.addEventListener("submit", event => { event.preventDefault(); if(live)stopLive();ask(input.value); });
 const scope = E("p", "Assistance à votre espace de travail", "assistant-mode");
 const welcome = () => E("p", "Bonjour. Demandez une explication ou tapez « rechercher : scanner » pour explorer votre espace autorisé.", "assistant-welcome");
 const resetConversation = () => {
  chatEpoch++;
  stopSpeech();
  clearLocal();
  lastReply = null;
  voiceNotice.textContent = "";
  history.replaceChildren(welcome());
  exchanges.length = 0;
  input.value = "";
  busyNote.textContent = "";
 };
 async function ask(raw) {
  const question = raw.trim();
  if (closed || pending || !question) return;
  const device = current, stamp = chatEpoch;
  const point = device?.events.at(-1)?.sequence ?? null;
  const responseLanguage = language.value;
  pending = true;
  send.disabled = true;
  busyNote.textContent = "Réponse en cours…";
  input.value = "";
  history.append(E("p", question, "assistant-question"));
  history.scrollTop = history.scrollHeight;
  try {
   let result;
   const searchCommand=question.match(/^(?:rechercher?|cherche|search)(?:\s*[:：])?\s+(.+)$/i);
   if(searchCommand&&opts.search){
    const data=await opts.search(searchCommand[1].slice(0,120));
    if(closed||stamp!==chatEpoch)return;
    const items=E("div",null,"assistant-results");
    items.append(E("strong","Recherche interne · périmètre autorisé"));
    for(const row of data.results||[]){
     const entry=E("div");entry.append(E("p",row.label+" · "+row.id+" · "+row.state));
     if(opts.act)entry.append(B(row.kind==="equipment"?"Consulter le parc":"Consulter les dossiers",()=>{toggle(false);opts.act(row.destination);}));
     items.append(entry);
    }
    if(!data.results?.length)items.append(E("p","Aucun résultat dans votre espace."));
    history.append(items);stopLive();return;
   }
   const draftCommand=question.match(/^(?:créer|creer|préparer|preparer) (?:un )?signalement\s*[:：]\s*(.+)$/i);
   if(draftCommand){
    stopLive();
    if(!opts.draftIncident){history.append(E("p","Votre rôle ne permet pas de créer un signalement."));return;}
    const description=draftCommand[1].trim().slice(0,240);
    const preview=E("div",null,"assistant-results");
    preview.append(E("strong","Signalement de démonstration à vérifier"),E("p",description),E("p","Aucune création automatique. Ne saisir aucune donnée personnelle ou patient."));
    preview.append(B("Préparer le formulaire",()=>{if(!closed&&stamp===chatEpoch){opts.draftIncident(description);toggle(false);}}));
    history.append(preview);return;
   }
   if (localModel && localLanguage === responseLanguage.slice(0, 2)) {
    const equipment = device ? device.family + " · " + labels[device.status] : "ND";
    const reply = await localModel.prompt(JSON.stringify({workspace:opts.roleLabel,
     equipment, question}));
    result = typeof reply === "string" && reply.trim() ?
     {llm_status:"generated",text:reply.trim().slice(0, 1800),llm_model:"Gemini Nano sur l’appareil"} : {};
   } else {
    const submit = () => opts.chat(device?.id ?? null, point, question, exchanges.slice(-2), responseLanguage.slice(0, 2));
    result = await submit();
    const deadline = Date.now() + 70000;
    while ((result.llm_status === "starting" || result.llm_status === "pending") && Date.now() < deadline) {
     busyNote.textContent = result.llm_status === "starting" ? "Démarrage du moteur…" : "RoboCare AI rédige…";
     await new Promise(resolve => setTimeout(resolve, 1400));
     if (closed || stamp !== chatEpoch) return;
     result = result.llm_status === "pending" ? await opts.poll(result.job_id) : await submit();
    }
   }
   if (closed || stamp !== chatEpoch) return;
   if (result.llm_status === "generated") {
    const source = A(E("details", null, "assistant-source"), E("summary", "À propos de la réponse"),
     E("p", result.llm_model + " · génération à vérifier. Aucune action exécutée."));
    history.append(E("p", result.text), source);
    if(result.feedback_receipt&&opts.feedback){
     const group=E("div",null,"assistant-feedback"),notice=E("span","Votre avis sur cette réponse ?");
     const buttons=["helpful","unhelpful"].map((rating,i)=>B(i?"👎 À améliorer":"👍 Utile",async()=>{
      buttons.forEach(b=>b.disabled=true);
      try{await opts.feedback(result.feedback_receipt,rating);if(!closed&&stamp===chatEpoch)notice.textContent="Avis enregistré pour évaluation. Aucun entraînement automatique.";}
      catch{if(!closed&&stamp===chatEpoch){notice.textContent="Avis non enregistré. Réessayez.";buttons.forEach(b=>b.disabled=false);}}
     }));group.append(notice,...buttons);history.append(group);
    }
    lastReply = {text: result.text, language: responseLanguage};
    modelMode.textContent = result.llm_model;
    exchanges.push({question, reply: result.text.slice(0, 720)});
    if (exchanges.length > 2) exchanges.shift();
    if(live){const cycle=voiceEpoch;if(!speakReply(lastReply,()=>{if(live&&cycle===voiceEpoch)beginRecognition(true);}))stopLive();}
   } else {
    const text = result.llm_status === "busy" ? "Une génération est déjà en cours. Tu peux renvoyer ton message dans quelques instants." :
     result.llm_status === "starting" || result.llm_status === "pending" ? "Le délai de réponse a été dépassé." :
     "Le moteur de conversation est indisponible sur ce service pour le moment.";
    history.append(E("p", text));
    input.value = question;stopLive();
   }
   const actionLabels = {open_cases:"Ouvrir les dossiers",open_fleet:"Ouvrir le parc",open_dashboard:"Ouvrir le tableau de bord",open_messages:"Ouvrir la messagerie",draft_incident:"Ouvrir un brouillon"};
   if (opts.act && Object.hasOwn(actionLabels, result.workspace_action)) {
    history.append(B(actionLabels[result.workspace_action], () => {
     toggle(false);
     opts.act(result.workspace_action);
    }));
   }
   while (history.childElementCount > 30) history.firstChild.remove();
   history.scrollTop = history.scrollHeight;
  } catch {
   if (!closed && stamp === chatEpoch) stopLive();
   if (!closed && stamp === chatEpoch) history.append(E("p", "Réponse indisponible. Réessayez dans quelques instants."));
  } finally {
   pending = false;
   send.disabled = false;
   if (stamp === chatEpoch) busyNote.textContent = "";
  }
 }
 const heading = E("h3", "RoboCare AI");
 heading.id = "assistant-title";
 chat.setAttribute("aria-labelledby", heading.id);
 const header = A(E("div", null, "assistant-header"), heading, modelMode);
 const reset = B("Effacer la conversation", resetConversation);
 const search=B("Rechercher",()=>{stopLive();input.value="rechercher : ";input.focus();});
 const tools=A(E("div",null,"assistant-prompts"),search);
 reset.className = "assistant-reset";
 history.append(welcome());
 chat.append(header, B("Fermer", () => toggle(false)), scope, history, tools, composer, voiceControls, enableLocal, voiceNotice, busyNote, reset);

 document.body.append(chat, chatToggle);
 return {
  open() { toggle(true); },
  setEquipment(device) {
   current = device;
   scope.textContent = device ? device.family + " · " + device.id + " · rejeu" : "Assistance à votre espace de travail";
  },
  dispose() {
   closed = true;
   chatEpoch++;
   stopSpeech();
   clearLocal();
   chat.remove();
   chatToggle.remove();
  }
 };
};

window.mountEquipmentMonitor=function(root,fetchSnapshot,opts={}){
 let seq=0,selected=opts.deviceId||"",timer=null,busy=false,closed=false,epoch=0;
 const picker=E("select");picker.id="equipment-monitor-select";picker.setAttribute("aria-label","Machine à surveiller");
 const stage=E("div"),mediaRoot=E("div"),status=E("p","Gris — aucun flux consulté","muted");status.id="equipment-monitor-status";status.setAttribute("role","status");
 stage.id="equipment-flow";mediaRoot.id="equipment-media";
 const time = E("p", "Temps et latence : ND");
 time.id = "equipment-monitor-time";
 const next = B("Point suivant", tick);
 function tick() {
  if (!root.isConnected) { dispose(); return; }
  if (busy || document.visibilityState === "hidden") return;
  seq = (seq + 1) % 8;
  load();
 }
 let lastMedia=null,clearMedia=()=>{};
 const fleetStatus = new Map();
 const trace = E("div", null, "flow-trace");
 const timeline = E("div", null, "flow-timeline");
 const journal = A(E("details", null, "equipment-journal"), E("summary", "Journal technique du rejeu"), timeline);
 const audioScope = E("div", null, "equipment-audio");
 audioScope.hidden = true;
 const flowGrid = A(E("div", null, "equipment-console"), mediaRoot, stage, audioScope);
 const sourceNote = E("p", "Rejeu automatique · télémétrie hospitalière non raccordée", "muted");
 const toolbar = A(E("div", null, "replay-controls"), picker, next);
 const health = A(E("div", null, "equipment-health"), status, time);
 const alerts = replayAlerts();
 const fleet = E("div", null, "equipment-fleet");
 const fleetSummary = E("div", null, "fleet-summary");
 const fleetOverview = E("div",null,"fleet-overview");
 const fleetCards = new Map();
 const fleetPanel = A(E("details", null, "fleet-panel"), E("summary", "Grille des équipements du périmètre"), fleetSummary, fleet);
 function updateFleet(devices) {
  for (const [id, card] of fleetCards) {
   if (!devices.some(device => device.id === id)) { card.remove(); fleetCards.delete(id); }
  }
  for (const device of devices) {
   let card = fleetCards.get(device.id);
   if (!card) {
    card = B("", () => { selected = device.id; picker.value = selected; load(); });
    card.classList.add("fleet-device");
    fleet.append(card);
    fleetCards.set(device.id, card);
   }
   card.textContent = device.family + " · " + device.id + " · " + labels[device.status];
   card.dataset.health = device.status;
   card.setAttribute("aria-pressed", String(selected === device.id));
  }
 }
 picker.addEventListener("change", () => { selected = picker.value; load(); });
 root.replaceChildren(A(E("div", null, "equipment-page-heading"),
  E("h2", "Supervision des équipements"), sourceNote), toolbar, health, fleetOverview, fleetPanel, flowGrid, alerts.view, journal);
 load();
 if (!opts.static) timer = setInterval(tick, 3000);
 return dispose;

 function dispose() {
  closed = true;
  epoch++;
  if (timer) clearInterval(timer);
  timer = null;
  clearMedia();
  alerts.close();
  mediaRoot.replaceChildren();
 }

 function show(snapshot, rtt) {
  updateFleet(snapshot.devices);
  fleetOverview.replaceChildren(fleetDistribution(snapshot.devices));
  fleetSummary.replaceChildren(...Object.entries({red:"Critiques",orange:"En vigilance",gray:"Sans données",green:"Normaux"})
   .map(([state,label]) => E("span", label + " · " + (snapshot.counts[state] ?? 0))));
  const changes = [];
  for (const device of snapshot.devices) {
   const last = device.events.at(-1);
   const previous = fleetStatus.get(device.id);
   if (previous && last.sequence > previous.sequence && device.status !== previous.status)
    changes.push({device, last});
   fleetStatus.set(device.id, {sequence:last.sequence, status:device.status});
  }
  const priority = {red:0, orange:1, gray:2, green:3};
  changes.sort((a,b) => priority[a.device.status] - priority[b.device.status]);
  if (changes.length) alerts.notify(changes[0].device, changes[0].last, true);
  if (!snapshot.devices.length) {
   stage.replaceChildren(E("p", "Aucun équipement dans ce périmètre."));
   clearMedia();
   mediaRoot.replaceChildren();
   audioScope.hidden = true;
   timeline.replaceChildren();
   opts.onDevice?.(null);
   lastMedia = null;
   return;
  }
  if (!snapshot.devices.some(device => device.id === selected)) selected = snapshot.devices[0].id;
  if (!picker.options.length) {
   picker.replaceChildren(...snapshot.devices.map(device => {
    const option = E("option", device.family + " · " + device.id + " · " + device.service);
    option.value = device.id;
    return option;
   }));
  }
  picker.value = selected;
  const device = snapshot.devices.find(item => item.id === selected);
  const last = device.events[device.events.length - 1];
  opts.onDevice?.(device);
  status.textContent = labels[device.status] + " · " + device.family;
  status.dataset.health = device.status;
  const transport = opts.static ? "temps de calcul local" : "aller-retour HTTP mesuré";
  time.textContent = transport + " : " + rtt.toFixed(1) + " ms · latence capteur réelle : ND";
  const tags = A(E("div", null, "instrument-heading"), E("h3", "Signal séquentiel"),
   E("span", "Point " + (last.sequence + 1) + " / 8", "muted"));
  const value = E("strong", last.value == null ? "ND" : last.value + " / 100", "trace-value");
  const chart = graph(device.events);
  chart.setAttribute("aria-label", "Indice synthétique du rejeu " + device.id);
  trace.replaceChildren(value, E("span", "Indice simulé", "muted"), chart);
  stage.replaceChildren(tags, trace, E("p", "Dernier événement simulé · " + last.log, "flow-note"),
   E("p", "Prévision de panne à plusieurs jours ou mois : ND", "flow-note"));
  const header = E("tr");
  for (const label of ["Point", "Émis (UTC)", "Reçu (UTC)", "Délai simulé (ms)", "Indice", "État simulé"]) {
   const th = E("th", label);
   th.scope = "col";
   header.append(th);
  }
  const body = E("tbody");
  for (const row of device.events) {
   const item = E("tr");
   item.append(E("td", String(row.sequence + 1)));
   for (const timestamp of [row.event_utc, row.received_utc]) {
    const cell = E("td", timestamp ? null : "ND");
    if (timestamp) {
     const utc = new Date(timestamp).toISOString();
     const timeLabel = E("time", utc.slice(11, 23));
     timeLabel.dateTime = utc;
     timeLabel.title = utc;
     cell.append(timeLabel);
    }
    item.append(cell);
   }
   for (const value of [row.simulated_latency_ms ?? "ND", row.value ?? "ND", labels[row.status] + " · " + row.log])
    item.append(E("td", String(value)));
   body.append(item);
  }
  timeline.replaceChildren(A(E("div", null, "tablewrap"), A(E("table"), A(E("thead"), header), body)));
  if (lastMedia !== selected) {
   clearMedia();
   clearMedia = media(mediaRoot, audioScope, device, opts.openAudioLibrary);
   lastMedia = selected;
  }
 }

 async function load() {
  if (closed || busy) return;
  busy = true;
  const request = ++epoch, started = performance.now();
  try {
   const snapshot = await fetchSnapshot(seq);
   if (!closed && request === epoch) show(snapshot, performance.now() - started);
  } catch {
   if (!closed) {
    clearMedia();
    opts.onDevice?.(null);
    alerts.reset();
    updateFleet([]);
    fleetSummary.replaceChildren();
    fleetOverview.replaceChildren(fleetDistribution([]));
    status.textContent = "Gris — flux inaccessible";
    status.dataset.health = "gray";
    time.textContent = "Latence et fraîcheur : ND";
    stage.replaceChildren();
    mediaRoot.replaceChildren();
    audioScope.hidden = true;
    timeline.replaceChildren();
    lastMedia = null;
    fleetStatus.clear();
   }
  } finally { busy = false; }
 }
}
})();
