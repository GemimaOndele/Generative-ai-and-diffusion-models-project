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
function syntheticSound(index){const C=window.AudioContext||window.webkitAudioContext;if(!C)return;const ctx=new C();ctx.resume().then(()=>{const osc=ctx.createOscillator(),gain=ctx.createGain();osc.type="sine";osc.frequency.value=180+index*25;gain.gain.setValueAtTime(.055,ctx.currentTime);gain.gain.exponentialRampToValueAtTime(.001,ctx.currentTime+.65);osc.connect(gain).connect(ctx.destination);osc.start();osc.stop(ctx.currentTime+.7);osc.onended=()=>ctx.close()}).catch(()=>ctx.close())}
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
   A(E("div", null, "media-links"), externalLink("Source · " + reference.license, reference.source), snap), canvas);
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
   externalLink(p.author + " · " + p.license, p.source));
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

const assistantQuestions=["Quel est l'état du flux ?","Quelle est la tendance ?","Quelle action de maintenance proposer ?","Pourquoi une donnée est-elle ND ?"];
function previewAnswer(d,question){
 const tail=d.events.slice(-3).map(e=>e.value),projected=tail.length===3&&tail.every(v=>Number.isFinite(v))?Math.max(0,Math.min(100,tail[2]+(tail[2]-tail[0])/2)):null;
 const rec={gray:"Vérifier la disponibilité et la provenance des données avec le technicien ; ne pas conclure à un état normal.",green:"Conserver la surveillance de démonstration et la traçabilité du dossier.",orange:"Proposer une revue technique du dossier et une vérification des données avant toute décision.",red:"Soumettre le dossier à la qualification du technicien et à la validation du responsable biomédical ; aucun arrêt ni achat automatique."};
 const answers=["État simulé : "+d.status+". Indice abstrait : "+(d.value??"ND")+". Latence capteur réelle : ND.",(projected==null?"Projection ND : trois mesures consécutives valides sont nécessaires.":"Projection pédagogique au point suivant : "+projected+"/100, à partir de trois points consécutifs (pente moyenne).")+" Ce n'est pas une probabilité de panne ni une prévision clinique.",rec[d.status],"ND signifie donnée absente, invalide ou non mesurée. Une absence n'est jamais un état vert. Aucun capteur réel n'est raccordé."];
 return {text:answers[assistantQuestions.indexOf(question)]||"Question hors périmètre. Sélectionnez une question de démonstration ; aucune saisie libre n'est conservée.",sources:["RCS-38 : équipement et rejeu synthétique","RCS-39 : validation humaine"]};
}
function loginScene(){const v=document.getElementById("login-scene-video"),b=document.getElementById("login-video-toggle");if(!v||!b)return;const stop=()=>{v.pause();v.removeAttribute("src");v.load();v.hidden=true;b.setAttribute("aria-pressed","false");b.textContent="Voir le scanner en mouvement"};b.addEventListener("click",async()=>{if(!v.hidden){stop();return}v.src=v.dataset.src;v.muted=true;v.hidden=false;try{await v.play();b.setAttribute("aria-pressed","true");b.textContent="Arrêter la vidéo d'accueil"}catch(e){stop()}});new MutationObserver(()=>{const screen=document.getElementById("access-screen");if(!v.hidden&&(document.body.classList.contains("signed-in")||(screen&&screen.hidden)))stop()}).observe(document.body,{attributes:true,subtree:true,attributeFilter:["class","hidden"]});window.addEventListener("pagehide",stop)}
loginScene();

window.mountEquipmentMonitor=function(root,fetchSnapshot,opts={}){
 let seq=0,selected=opts.deviceId||"",timer=null,busy=false,closed=false,epoch=0;
 const picker=E("select");picker.id="equipment-monitor-select";picker.setAttribute("aria-label","Machine à surveiller");
 const stage=E("div"),mediaRoot=E("div"),status=E("p","Gris — aucun flux consulté","muted");status.id="equipment-monitor-status";status.setAttribute("role","status");
 stage.id="equipment-flow";mediaRoot.id="equipment-media";
 const time=E("p","Temps et latence : ND");time.id="equipment-monitor-time";const play=B("Démarrer le rejeu",()=>{if(timer){clearInterval(timer);timer=null;play.textContent="Démarrer le rejeu";return}play.textContent="Mettre le rejeu en pause";timer=setInterval(()=>{if(!root.isConnected){dispose();return}if(!busy){seq=(seq+1)%8;load()}},2000);load()});
 const refresh=B("Actualiser le flux",()=>load()),next=B("Point suivant",()=>{if(!busy){seq=(seq+1)%8;load()}});
 let lastMedia=null,current=null,chatEpoch=0,clearMedia=()=>{};
 const chat=E("section",null,"maintenance-chat"),history=E("div",null,"maintenance-chat-log");chat.id="maintenance-assistant";chat.classList.add("chat-collapsed");const chatToggle=B("Assistant · règles",()=>{chat.classList.toggle("chat-collapsed");chatToggle.setAttribute("aria-expanded",String(!chat.classList.contains("chat-collapsed")))});chatToggle.className="assistant-launcher";chatToggle.setAttribute("aria-expanded","false");chatToggle.setAttribute("aria-controls","maintenance-assistant");chat.prepend(B("Fermer",()=>{chat.classList.add("chat-collapsed");chatToggle.setAttribute("aria-expanded","false")}));history.setAttribute("role","log");history.setAttribute("aria-label","Conversation de maintenance");history.setAttribute("aria-live","polite");
 const input=E("input");input.maxLength=180;input.placeholder="Question de démonstration, sans donnée personnelle";input.setAttribute("aria-label","Question de maintenance");
 const ask=async question=>{if(!current||closed||!question.trim())return;const d=current,stamp=chatEpoch,point=d.events[d.events.length-1].sequence;input.value="";const q=assistantQuestions.includes(question)?question:"Question hors scénario (non conservée)";history.append(E("p","Vous · "+d.id+" · T"+point+" : "+q,"assistant-question"));try{const result=opts.ask?await opts.ask(d.id,point,assistantQuestions.includes(question)?question:"hors scénario"):previewAnswer(d,question);if(closed||stamp!==chatEpoch)return;history.append(E("p","RoboCare · "+result.text),E("small",(result.sources||[]).join(" · ")));if(result.llm_status==="generated"){history.append(E("p","Reformulation LLM à vérifier · "+result.llm_explanation),E("small",result.llm_model+" · route "+result.llm_route+" · "+result.llm_latency_ms+" ms"));}else if(result.llm_status==="unavailable"){history.append(E("small","Modèle indisponible · résultat calculé affiché"));}while(history.childElementCount>30)history.firstChild.remove();history.scrollTop=history.scrollHeight}catch(e){if(!closed&&stamp===chatEpoch)history.append(E("p","Assistant indisponible. Aucune action déclenchée."))}};
 const tools = E("div", null, "assistant-prompts");
 for (const question of assistantQuestions) tools.append(B(question, () => ask(question)));
 const welcome = () => E("p", "Choisissez une question sur l’équipement sélectionné.", "assistant-welcome");
 history.append(welcome());
 const heading = E("h3", "Assistant de maintenance");
 heading.id = "assistant-title";
 chat.setAttribute("aria-labelledby", heading.id);
 const header = A(E("div", null, "assistant-header"), heading,
   E("span", "Résultats calculés · explication LLM selon disponibilité", "assistant-mode"));
 const send = B("Envoyer", () => ask(input.value));
 const composer = A(E("div", null, "assistant-composer"), input, send);
 const reset = B("Effacer la conversation", () => {
   chatEpoch++;
   history.replaceChildren(welcome());
   input.value = "";
 });
 reset.className = "assistant-reset";
 chat.prepend(header);
 chat.append(history, tools, composer, reset);
 input.addEventListener("keydown", event => {
   if (event.key === "Enter") {
     event.preventDefault();
     ask(input.value);
   }
 });

 const trace = E("div", null, "flow-trace");
 const timeline = E("div", null, "flow-timeline");
 const journal = A(E("details", null, "equipment-journal"), E("summary", "Journal technique du rejeu"), timeline);
 const audioScope = E("div", null, "equipment-audio");
 audioScope.hidden = true;
 const flowGrid = A(E("div", null, "equipment-console"), mediaRoot, stage, audioScope);
 const sourceNote = E("p", "Rejeu de huit points · télémétrie hospitalière non raccordée", "muted");
 const toolbar = A(E("div", null, "replay-controls"), picker, play, next, refresh);
 const health = A(E("div", null, "equipment-health"), status, time);
 picker.addEventListener("change", () => { selected = picker.value; load(); });
 root.replaceChildren(A(E("div", null, "equipment-page-heading"),
  E("h2", "Supervision des équipements"), sourceNote), toolbar, health, flowGrid, journal);
 if (opts.ask || opts.assistant) document.body.append(chat, chatToggle);
 load();
 return dispose;

 function dispose() {
  chat.remove();
  chatToggle.remove();
  closed = true;
  epoch++;
  if (timer) clearInterval(timer);
  timer = null;
  clearMedia();
  mediaRoot.replaceChildren();
 }

 function show(snapshot, rtt) {
  if (!snapshot.devices.length) {
   stage.replaceChildren(E("p", "Aucun équipement dans ce périmètre."));
   clearMedia();
   mediaRoot.replaceChildren();
   audioScope.hidden = true;
   timeline.replaceChildren();
   current = null;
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
  if (current && current.id !== device.id) {
   chatEpoch++;
   history.replaceChildren(welcome());
  }
  current = device;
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
  stage.replaceChildren(tags, trace, E("p", "Dernier événement simulé · " + last.log, "flow-note"));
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
    current = null;
    chatEpoch++;
    history.replaceChildren(welcome());
    status.textContent = "Gris — flux inaccessible";
    status.dataset.health = "gray";
    time.textContent = "Latence et fraîcheur : ND";
    stage.replaceChildren();
    mediaRoot.replaceChildren();
    audioScope.hidden = true;
    timeline.replaceChildren();
    lastMedia = null;
    if (timer) clearInterval(timer);
    timer = null;
    play.textContent = "Démarrer le rejeu";
   }
  } finally { busy = false; }
 }
}
})();
