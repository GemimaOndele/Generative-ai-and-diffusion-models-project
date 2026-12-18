const rcsTranslate=value=>window.RCSLocale?.translate(value)??value;
/* Shared equipment view. No external data transfers; every series is synthetic. */
(function(){
"use strict";
const E=(tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n};
const A=(n,...x)=>{n.append(...x);return n};
const B=(text,fn)=>{const b=E("button",text,"secondary");b.type="button";b.addEventListener("click",fn);return b};
const labels={green:"Vert — normal simulé",orange:"Orange — vigilance simulée",red:"Rouge — critique simulé",gray:"Gris — donnée absente"};
function graph(events, metric="value"){
 const ns="http://www.w3.org/2000/svg",s=document.createElementNS(ns,"svg");s.setAttribute("viewBox","0 0 640 180");s.setAttribute("role","img");s.setAttribute("aria-label",metric==="value"?"Flux par machine — indice synthétique":"Délai de réception simulé (ms)");s.classList.add("chart");
 const draw=(tag,attrs,text)=>{const n=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);if(text)n.textContent=text;s.append(n)};
 const scale=metric==="value"?100:Math.max(4,Math.ceil(Math.max(0,...events.map(e=>Number(e[metric])||0))/4)*4);
 for(const v of [0,scale/4,scale/2,3*scale/4,scale]){const y=152-v/scale*135;draw("line",{x1:40,y1:y,x2:610,y2:y,stroke:"currentColor",opacity:".17"});draw("text",{x:30,y:y+4,"text-anchor":"end","font-size":14,fill:"currentColor"},String(v))}
 let prev=null;events.forEach((e,i)=>{const x=40+i*570/7;draw("text",{x,y:169,"text-anchor":"middle","font-size":14,fill:"currentColor"},String(e.sequence+1));if(e[metric]==null){prev=null;return}const y=152-e[metric]/scale*135;if(prev)draw("line",{x1:prev[0],y1:prev[1],x2:x,y2:y,stroke:"#66ada4","stroke-width":3});draw("circle",{cx:x,cy:y,r:4,fill:"#66ada4"});prev=[x,y]});return s;
}
function fleetDistribution(devices){
 const figure=E("figure",null,"operation-chart fleet-distribution");
 const caption=E("figcaption","État du parc — rejeu");
 const note=E("p","Équipements visibles au dernier point simulé · aucune disponibilité réelle mesurée.");
 const states=[["green","Normal","#65b99c"],["orange","Vigilance","#e9b86a"],["red","Critique","#d6868b"],["gray","Sans données","#8b9aaa"]];
 figure.append(caption,note);
 if(!devices.length){figure.append(E("p","Aucun équipement dans ce périmètre."));return figure;}
 const ns="http://www.w3.org/2000/svg",svg=document.createElementNS(ns,"svg");svg.setAttribute("viewBox","0 0 320 155");svg.setAttribute("aria-hidden","true");
 const draw=(tag,attrs,text)=>{const n=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,v));if(text!=null)n.textContent=text;svg.append(n);};
 const legend=E("ul",null,"chart-legend");
 states.forEach(([state,label,color],i)=>{
  const count=devices.filter(d=>d.status===state).length,y=12+i*36;
  draw("rect",{x:112,y,width:186,height:20,rx:4,fill:"currentColor","fill-opacity":".12"});
  if(count)draw("rect",{x:112,y,width:186*count/devices.length,height:20,rx:4,fill:color});
  draw("text",{x:4,y:y+14,"font-size":11,fill:"currentColor"},label);
  draw("text",{x:309,y:y+14,"font-size":11,"text-anchor":"end",fill:"currentColor"},String(count));
  const li=E("li"),dot=document.createElementNS(ns,"svg");dot.setAttribute("viewBox","0 0 12 12");dot.setAttribute("aria-hidden","true");
  const circle=document.createElementNS(ns,"circle");Object.entries({cx:6,cy:6,r:5,fill:color}).forEach(([k,v])=>circle.setAttribute(k,v));dot.append(circle);li.append(dot,document.createTextNode(label),E("strong",String(count)));legend.append(li);
 });
 figure.append(svg,legend);return figure;
}
function syntheticSound(index){const C=window.AudioContext||window.webkitAudioContext;if(!C)return;const ctx=new C();ctx.resume().then(()=>{const osc=ctx.createOscillator(),gain=ctx.createGain();osc.type="sine";osc.frequency.value=180+index*25;gain.gain.setValueAtTime(.055,ctx.currentTime);gain.gain.exponentialRampToValueAtTime(.001,ctx.currentTime+.65);osc.connect(gain).connect(ctx.destination);osc.start();osc.stop(ctx.currentTime+.7);osc.onended=()=>ctx.close()}).catch(()=>ctx.close())}
// Browsers require a user gesture before audio playback. Unlock on the normal
// sign-in interaction; no separate activation click is needed.
let alertAudio=null;
function unlockAlertAudio(){const Audio=window.AudioContext||window.webkitAudioContext;if(!Audio)return;try{if(!alertAudio||alertAudio.state==="closed")alertAudio=new Audio();if(alertAudio.state==="suspended")alertAudio.resume().catch(()=>{});}catch{}}
document.addEventListener("pointerdown",unlockAlertAudio,{passive:true});
document.addEventListener("keydown",unlockAlertAudio);
function replayAlerts(){
 // Distinct product notifications, not IEC medical alarms or emergency sirens.
 const patterns={green:[[440,560,.18],[660,880,.24]],orange:[[560,620,.23],[560,620,.23],[680,740,.32]],red:[[820,540,.36],[540,820,.36],[820,540,.36],[540,820,.36]],gray:[[420,310,.42],[300,220,.42]]};
 const waveforms={green:"sine",orange:"triangle",red:"triangle",gray:"triangle"};
 const names={green:"Retour normal",orange:"Vigilance",red:"Critique",gray:"Données insuffisantes"};
 const volume=E("input");volume.id="replay-alert-volume";volume.type="range";volume.min="0";volume.max="100";volume.value="80";
 try{const saved=localStorage.getItem("rcs-alert-volume");if(saved!==null&&Number.isFinite(Number(saved)))volume.value=String(Math.min(100,Math.max(0,Number(saved))));}catch{}
 volume.addEventListener("input",()=>{try{localStorage.setItem("rcs-alert-volume",volume.value);}catch{}});
 const label=E("label",rcsTranslate("Volume des alertes"));label.htmlFor=volume.id;
 let muted=false,lastTone=0,lastPriority=4,activeNodes=[],disposed=false;
 const priority={red:0,orange:1,gray:2,green:3};
 const notice=E("p","Aucun changement d’état sur ce rejeu.","replay-alert-latest");notice.setAttribute("role","status");
 const message=E("p","Sons de démonstration · volume réglable.","muted");
 function silence(){for(const node of activeNodes){try{node.stop();node.disconnect();}catch{}}activeNodes=[];}
 const button=B(rcsTranslate("Couper le son"),()=>{muted=!muted;if(muted)silence();button.textContent=muted?"Rétablir le son":"Couper le son";button.setAttribute("aria-pressed",String(muted));});
 button.setAttribute("aria-pressed","false");
 const ack=B(rcsTranslate("Acquitter"),()=>{silence();ack.disabled=true;message.textContent="Alerte acquittée. L’état de la machine reste inchangé.";});ack.disabled=true;
 function signal(state,force=false){let setting="all";try{setting=localStorage.getItem("rcs-notice-level")||"all";}catch{}if(disposed||!force&&(muted||setting==="silent"||setting==="priority"&&state==="green"))return;if(document.visibilityState==="hidden"||!alertAudio||alertAudio.state!=="running"){message.textContent="Audio bloqué par le navigateur ; l’alerte visuelle reste disponible.";return;}
 const level=Number(volume.value)/100;if(!level)return;if(!force&&Date.now()-lastTone<2500&&priority[state]>=lastPriority)return;
 silence();lastTone=Date.now();lastPriority=priority[state];let at=alertAudio.currentTime+.04;
 for(const [from,to,duration] of patterns[state]||[]){const osc=alertAudio.createOscillator(),gain=alertAudio.createGain();osc.type=waveforms[state];osc.frequency.setValueAtTime(from,at);osc.frequency.linearRampToValueAtTime(to,at+duration*.8);
 const peak=Math.max(.002,level*(state==="red"?.65:state==="green"?.34:.53));
 gain.gain.setValueAtTime(.001,at);gain.gain.exponentialRampToValueAtTime(peak,at+.035);gain.gain.setValueAtTime(peak*.8,at+duration*.7);gain.gain.exponentialRampToValueAtTime(.001,at+duration);
 osc.connect(gain);gain.connect(alertAudio.destination);osc.start(at);osc.stop(at+duration+.01);activeNodes.push(osc);osc.onended=()=>{osc.disconnect();gain.disconnect();activeNodes=activeNodes.filter(n=>n!==osc);};at+=duration+.13;}
 message.textContent=(force?"Essai sonore : ":"Son émis : ")+names[state]+". Simulation uniquement.";
 }
 const tests=E("div",null,"alert-sound-tests");for(const state of ["green","orange","red","gray"]){const test=B("Tester "+names[state].toLowerCase(),()=>{unlockAlertAudio();setTimeout(()=>signal(state,true),100);});test.dataset.health=state;tests.append(test);}
 const settings=A(E("details",null,"replay-sound-settings"),E("summary",rcsTranslate("ⓘ Son et volume")),button,tests,message,A(E("div",null,"replay-volume"),label,volume));
 return {view:A(E("div",null,"replay-alerts"),E("h3",rcsTranslate("Alertes automatiques")),notice,ack,settings),
 notify(device,row,visible){notice.textContent=device.family+" · "+labels[device.status]+" · point "+(row.sequence+1);notice.dataset.health=device.status;ack.disabled=false;notice.classList.remove("replay-alert-pulse");requestAnimationFrame(()=>{if(notice.isConnected)notice.classList.add("replay-alert-pulse");});if(visible)signal(device.status);},
 reset(){silence();ack.disabled=true;lastPriority=4;lastTone=0;notice.textContent="Aucun changement d’état sur ce rejeu.";delete notice.dataset.health;},close(){disposed=true;muted=true;silence();}};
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
  E("h3", rcsTranslate("Médias documentaires")), E("span", "Documentation · hors télémétrie", "muted")));
 const collection=E("div",null,"media-collection");root.append(collection);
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
  const notice=E("p","","media-status");notice.setAttribute("role","status");
  video.addEventListener("loadedmetadata", () => { notice.textContent = "Vidéo prête · "+Math.ceil(video.duration)+" s"; });
  video.addEventListener("error", () => { notice.textContent = "Vidéo indisponible. Rechargez le média ou reconnectez-vous si votre session a expiré."; });
  const canvas = E("canvas");
  canvas.hidden = true;
  canvas.setAttribute("aria-label", "Image documentaire extraite du média " + reference.id);
  const snap = B("Extraire une image", () => {
   if (video.readyState < 2) {
    notice.textContent = "Lancez la vidéo avant la capture.";
    return;
   }
   canvas.width = video.videoWidth;
   canvas.height = video.videoHeight;
   canvas.getContext("2d").drawImage(video, 0, 0);
   canvas.hidden = false;
   notice.textContent = "Capture à " + video.currentTime.toFixed(2) + " s";
  });
  const view = A(E("div", null, "documentary-video"), E("h4","Vidéo · "+reference.id),video,
   A(E("div", null, "media-links"),
    A(E("details", null, "media-credits"), E("summary", "ⓘ Source et droits"), caption,externalLink(reference.license, reference.source)), snap),notice,canvas);
  disposers.push(() => { video.pause(); video.removeAttribute("src"); video.load(); });
  if (reference.type === "video_audio") {
   const audio = waveform(video);
   audioScope.append(audio.view);
   audioScope.hidden = false;
   disposers.push(audio.close);
  }
  collection.append(view);
 }
 if (p) {
  const image = E("img", null, "equipment-photo");
  image.src = p.path;
  image.alt = p.title;
  image.loading = "lazy";
  const label = A(E("figcaption"), E("strong", p.title),
   A(E("details", null, "media-credits"), E("summary", "Photo et droits"), externalLink(p.author + " · " + p.license, p.source)));
  collection.append(A(E("figure", null, references.length ? "documentary-photo companion-photo" : "documentary-photo"), image, label));
 }
 if (!references.length) root.append(E("p", "Vidéo documentaire indisponible pour cette vue.", "muted"));
 const audioNote = E("details", null, "audio-reference");
 audioNote.append(E("summary", "ⓘ Audio de référence et tests"));
 if (!references.some(reference => reference.type === "video_audio"))
  audioNote.append(E("p", "Aucune piste sonore de cette famille n’est disponible.", "muted"));
 if (openAudioLibrary) audioNote.append(B("Écouter les enregistrements industriels MIMII", openAudioLibrary));
 audioNote.append(A(E("details"), E("summary", "Son de test de l’interface"),
  E("p", "Tonalité synthétique indépendante des machines et des vidéos.", "muted"),
  B("Écouter le signal de test", () => syntheticSound(Number(device.id.slice(-2))))));
 root.append(audioNote);
 return () => { for (const dispose of disposers) dispose(); };
}

function loginScene(){
 const video=document.getElementById("login-scene-video");
 if(!video)return;
 const play=document.getElementById("login-scene-play"),next=document.getElementById("login-scene-next"),sound=document.getElementById("login-scene-sound"),status=document.getElementById("login-scene-status");
 const motion=matchMedia("(prefers-reduced-motion: reduce)");
 const playlist=[{src:video.dataset.src,label:"Atelier biomédical · extrait muet"},{src:video.dataset.next,label:"Banc IRM · piste documentaire"},{src:video.dataset.third,label:"Scanner · extrait muet"}];
 let index=0,paused=motion.matches,failures=0;
 function sync(){
  const running=!document.body.classList.contains("signed-in")&&!paused&&document.visibilityState==="visible";
  play.textContent=paused?"Lire la vidéo":"Pause vidéo";
  if(!running){video.pause();if(document.body.classList.contains("signed-in")){video.muted=true;sound.setAttribute("aria-pressed","false");sound.textContent="Activer le son";}return;}
  if(video.getAttribute("src")!==playlist[index].src){video.src=playlist[index].src;}
  status.textContent=playlist[index].label;
  video.play().catch(()=>{status.textContent=playlist[index].label+" · cliquez pour lire";paused=true;play.textContent="Lire la vidéo";});
 }
 function advance(){index=(index+1)%playlist.length;video.removeAttribute("src");video.load();sync();}
 play.addEventListener("click",()=>{paused=!paused;failures=0;sync();});
 next.addEventListener("click",()=>{failures=0;advance();});
 sound.addEventListener("click",()=>{video.muted=!video.muted;sound.setAttribute("aria-pressed",String(!video.muted));sound.textContent=video.muted?"Activer le son":"Couper le son";});
 video.addEventListener("playing",()=>{failures=0;video.parentElement.classList.add("scene-playing");});
 video.addEventListener("ended",()=>{if(!paused)advance();});
 video.addEventListener("error",()=>{video.parentElement.classList.remove("scene-playing");if(++failures<playlist.length)advance();else{paused=true;status.textContent="Vidéos temporairement indisponibles";sync();}});
 new MutationObserver(sync).observe(document.body,{attributes:true,attributeFilter:["class"]});
 motion.addEventListener("change",()=>{if(motion.matches)paused=true;sync();});
 document.addEventListener("visibilitychange",sync);sync();
}
loginScene();

function robocareSpeechText(value,lang){
 const clean = String(value??"").replace(/\r\n/g,"\n")
  .replace(/^\s*\x60{3}[^\n]*$/gm,"")
  .replace(/!\[([^\]]*)\]\([^)\n]+\)/g,"$1")
  .replace(/\[([^\]]+)\]\([^)\n]+\)/g,"$1")
  .replace(/^\s{0,3}#{1,6}\s+/gm,"")
  .replace(/^\s{0,3}>\s?/gm,"")
  .replace(/^\s*[-*_]{3,}\s*$/gm,"")
  .replace(/^\s*[-*+]\s+/gm,"")
  .replace(/\*\*([^*\n]+)\*\*|__([^_\n]+)__/g,(_,a,b)=>a??b)
  .replace(/\*([^*\n]+)\*|_([^_\n]+)_/g,(_,a,b)=>a??b)
  .replace(/\x60([^\x60\n]+)\x60/g,"$1")
  .replace(/^\s*\d+[.)]\s+/gm,m=>m.trim().replace(/[.)]$/,"")+". ")
  .replace(/\n+/g,". ").replace(/\.\s*\./g,". ").replace(/\s+/g," ").trim();
 // Pronunciation aliases are used exclusively for TTS, not displayed or stored.
 if (!/^fr(?:-|$)/i.test(String(lang??""))) return clean;
 // « RoboCare AI » se dit « Robotquère éyaye » : RoboCare à l’anglaise, puis les lettres A I.
 return clean.replace(/\bRobo\s*Care\s+A\.?I\b/gi,"Robotquère éyaye").replace(/\bRobo\s*Care\b/gi,"Robotquère")
  .replace(/^chat$/i,"tchat")
  .replace(/\b(ouvrir|ouvrez|fermer|fermez|utiliser|utilisez|consulter|consultez|lancer|lancez|dans|via|sur)\s+(le\s+|du\s+|un\s+|ce\s+|notre\s+|votre\s+)?chat\b/gi,(_,verb,article)=>verb+" "+(article||"")+"tchat")
  .replace(/\bchat(?=\s+(?:vocal|textuel|en ligne|de RoboCare|de l’assistant|de l'assistant)\b)/gi,"tchat");
}
function robocareSpeechChunks(text){
 const chunks=[];let remaining=text.trim();
 while(remaining.length>220){
  let cut=Math.max(remaining.lastIndexOf(". ",220),remaining.lastIndexOf("! ",220),remaining.lastIndexOf("? ",220));
  if(cut<80)cut=remaining.lastIndexOf(" ",220);
  if(cut<1){cut=remaining.indexOf(" ",220);if(cut<0)break;}
  chunks.push(remaining.slice(0,cut+1).trim());remaining=remaining.slice(cut+1).trimStart();
 }
 if(remaining)chunks.push(remaining);
 return chunks.filter(Boolean);
}
function robocareSpeechKey(value){return String(value??"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[^\p{L}\p{N}]+/gu," ").trim();}
function robocareLikelyEcho(input,spoken){
 const a=robocareSpeechKey(input),b=robocareSpeechKey(spoken);
 return a.length>=24&&b.includes(a);
}

window.RCSSpeech=Object.freeze({text:robocareSpeechText,chunks:robocareSpeechChunks,likelyEcho:robocareLikelyEcho});
window.mountRoboCareChat=function(opts={}){
 let current=null, closed=false, chatEpoch=0;
 const chat = E("section", null, "maintenance-chat");
 const history = E("div", null, "maintenance-chat-log");
 chat.id = "maintenance-assistant";
 chat.classList.add("chat-collapsed");
 const toggle = open => {
  if (!open) {stopSpeech();stopCamera();}
  chat.classList.toggle("chat-collapsed", !open);
  chatToggle.setAttribute("aria-expanded", String(open));
 };
 const chatToggle = B("", () => toggle(chat.classList.contains("chat-collapsed")));
 chatToggle.className = "assistant-launcher";
 // Text stays the accessible name; on small screens CSS shows only the icon.
 chatToggle.replaceChildren();
 {const icon=document.createElementNS("http://www.w3.org/2000/svg","svg");icon.setAttribute("viewBox","0 0 24 24");icon.setAttribute("aria-hidden","true");icon.setAttribute("class","assistant-launcher-icon");
  const path=document.createElementNS("http://www.w3.org/2000/svg","path");path.setAttribute("d","M4 5h16v10H9l-5 4zM8 9h8M8 12h5");path.setAttribute("fill","none");path.setAttribute("stroke","currentColor");path.setAttribute("stroke-width","2");path.setAttribute("stroke-linecap","round");path.setAttribute("stroke-linejoin","round");icon.append(path);
  const label=document.createElement("span");label.className="assistant-launcher-text";label.textContent="RoboCare AI";chatToggle.append(icon,label);}
 chatToggle.setAttribute("aria-expanded", "false");
 chatToggle.setAttribute("aria-controls", "maintenance-assistant");
 history.setAttribute("role", "log");
 history.setAttribute("aria-label", "Conversation RoboCare AI");
 history.setAttribute("aria-live", "polite");
 const input = E("textarea");
 input.rows=2;
 // Preserve pasted text even if the bounded server turn limit is exceeded.
 input.placeholder = "Écrivez votre message";
 input.setAttribute("aria-label", "Message à RoboCare AI");
 const language = E("select");
 language.setAttribute("aria-label", "Langue de RoboCare AI");
 for (const [tag, label] of [["fr-FR","Français"],["en-US","English"]]) {
  const option = E("option", label);
  option.value = tag;
  language.append(option);
 }
 language.value = "fr-FR";try{if(localStorage.getItem("rcs-ai-language")==="en-US")language.value="en-US";}catch{}
 const voiceNotice = E("p", "", "assistant-mode");
 voiceNotice.setAttribute("role", "status");
 let dictation=null,lastReply=null,speechPlaying=false,live=false,voiceEpoch=0,speechSequence=0,lastSpoken="",echoUntil=0,resumeInterruptedTurn=false;
 let speechEndedAt=null,micCheckEpoch=0,micCheckStream=null,micCheckContext=null,micCheckTimer=null;
 let browserSpeechApproved=false,recording=false,restartTimer=null,turnTimer=null,speechTimer=null,recordStopTimer=null,quietRestarts=0,stopRequested=false,baseText="";
 function permitBrowserSpeech(){if(browserSpeechApproved)return true;browserSpeechApproved=window.confirm("Le service vocal du navigateur peut traiter la voix ou le texte à distance. Ne communiquez aucune donnée patient, personnelle ou confidentielle. Autoriser pour cette session de démonstration ?");return browserSpeechApproved;}
 const rate=E("input");rate.type="range";rate.min=".85";rate.max="1.35";rate.step=".05";rate.value="1.1";try{const saved=localStorage.getItem("rcs-ai-rate");if(saved!==null&&Number.isFinite(Number(saved)))rate.value=String(Math.min(1.35,Math.max(.85,Number(saved))));}catch{}rate.addEventListener("input",()=>{try{localStorage.setItem("rcs-ai-rate",rate.value);}catch{}});rate.setAttribute("aria-label","Vitesse de lecture");
 const turnPause=E("select");turnPause.setAttribute("aria-label","Pause avant réponse automatique");
 for(const [ms,label] of [["manual","Manuelle · je termine mon tour"],["700",rcsTranslate("Naturelle · 0,7 s (Lia sur l’appareil)")],["1200","Rapide · 1,2 s"],["2000","Équilibrée · 2 s"],["3500","Longue · 3,5 s"]]){const option=E("option",label);option.value=ms;turnPause.append(option);}
 turnPause.value="2000";try{const saved=localStorage.getItem("rcs-turn-pause");if(["manual","700","1200","2000","3500"].includes(saved))turnPause.value=saved;}catch{}
 turnPause.addEventListener("change",()=>{clearTimeout(turnTimer);try{localStorage.setItem("rcs-turn-pause",turnPause.value);}catch{}if(window.RCSLiaLocal?.listening)window.RCSLiaLocal.configure({endMs:live?turnPause.value:"manual"});});
 const voiceChoice=E("select");voiceChoice.setAttribute("aria-label","Voix de lecture");
 // Lia on the device (Whisper, Piper/Kokoro, SmolVLM in this browser); the browser engine stays the fallback.
 const Lia=window.RCSLiaLocal||null;
 const engineChoice=E("select");engineChoice.setAttribute("aria-label",rcsTranslate("Moteur vocal"));
 for(const [value,label] of [["browser","Voix du navigateur"],["local","Lia sur l’appareil (local)"]]){const o=E("option",rcsTranslate(label));o.value=value;engineChoice.append(o);}
 let liaLocal=false;try{liaLocal=!!Lia&&localStorage.getItem("rcs-lia-engine")==="local";}catch{}engineChoice.value=liaLocal?"local":"browser";if(!Lia)engineChoice.disabled=true;
 const expressiveness=E("input");expressiveness.type="range";expressiveness.min=".4";expressiveness.max="1.6";expressiveness.step=".1";expressiveness.value="1";expressiveness.setAttribute("aria-label",rcsTranslate("Expressivité de la voix locale"));
 try{const saved=Number(localStorage.getItem("rcs-lia-expressiveness"));if(saved>=.4&&saved<=1.6)expressiveness.value=String(saved);}catch{}
 expressiveness.addEventListener("input",()=>{try{localStorage.setItem("rcs-lia-expressiveness",expressiveness.value);}catch{}});
 const liaStatus=E("p","","assistant-mode lia-status");liaStatus.setAttribute("role","status");liaStatus.setAttribute("aria-label",rcsTranslate("État de Lia sur l’appareil"));
 const liaMetrics=E("p","","assistant-mode");liaMetrics.setAttribute("aria-label",rcsTranslate("Mesures de Lia sur l’appareil"));
 let liaCaps=null,liaReady=null,liaWebgpu=false;
 const EN=()=>language.value.startsWith("en");
 const sec=ms=>(ms/1000).toLocaleString(EN()?"en-US":"fr-FR",{maximumFractionDigits:2})+" s";
 async function loadLocalVoices(){
  if(!Lia)return;let models;try{models=await Lia.manifest();liaCaps=liaCaps||await Lia.capabilities();}catch{return;}
  if(!liaLocal)return;liaWebgpu=Lia.state.device?Lia.state.device==="webgpu":liaCaps.profile==="complet";
  const lang=language.value.slice(0,2),previous=voiceChoice.value;voiceChoice.replaceChildren();
  for(const v of Lia.voices(models,lang,liaWebgpu)){const o=E("option",v.label+" · "+rcsTranslate(v.gender==="male"?"voix masculine":"voix féminine")+(v.engine==="kokoro"?" · WebGPU":""));o.value=v.id;voiceChoice.append(o);}
  let saved="";try{saved=localStorage.getItem("rcs-lia-voice-"+lang)||"";}catch{}
  const preferred=[saved,previous].find(id=>Array.from(voiceChoice.options).some(o=>o.value===id));if(preferred)voiceChoice.value=preferred;
 }
 function localVoice(){const lang=language.value.slice(0,2);return voiceChoice.value&&voiceChoice.value.startsWith(lang+"-")?voiceChoice.value:(lang==="en"?"en-kristin":"fr-siwis");}
 function liaFallback(reason){
  liaLocal=false;liaReady=null;engineChoice.value="browser";try{localStorage.setItem("rcs-lia-engine","browser");}catch{}
  liaStatus.textContent=rcsTranslate("Lia sur l’appareil indisponible")+" ("+reason+"). "+rcsTranslate("Retour à la voix du navigateur ; toutes les fonctions restent disponibles.");loadVoices();
 }
 function ensureLocal(){
  if(!Lia)return Promise.resolve(false);
  if(liaReady)return liaReady;
  liaReady=(async()=>{
   try{
    const models=await Lia.manifest();liaCaps=liaCaps||await Lia.capabilities();
    if(liaCaps.profile==="indisponible"){liaFallback(rcsTranslate("navigateur non compatible"));return false;}
    let consent=false;try{consent=localStorage.getItem("rcs-lia-consent-v1")==="yes";}catch{}
    const mb=Math.round(Lia.estimateMb(models,liaCaps.profile,localVoice(),false));
    if(!consent&&!window.confirm(rcsTranslate("Lia sur l’appareil télécharge une seule fois environ")+" "+mb+" "+rcsTranslate("Mo de modèles depuis Hugging Face (versions figées), puis les garde dans ce navigateur. Seuls les fichiers de modèles sont demandés : votre voix, vos images et vos textes restent sur cet appareil. Continuer ?"))){liaFallback(rcsTranslate("téléchargement refusé"));return false;}
    try{localStorage.setItem("rcs-lia-consent-v1","yes");}catch{}
    liaStatus.textContent=rcsTranslate("Préparation de Lia sur l’appareil…")+" "+rcsTranslate("profil")+" "+liaCaps.profile;
    const result=await Lia.enable({profile:liaCaps.profile,voice:localVoice()});
    liaWebgpu=result.device==="webgpu";await loadLocalVoices();
    const store=await Lia.storage();
    liaStatus.textContent=rcsTranslate("Lia sur l’appareil prête")+" · "+rcsTranslate("profil")+" "+liaCaps.profile+" ("+(liaWebgpu?"WebGPU":"WASM/CPU")+") · "+rcsTranslate("chargement")+" "+sec(result.total_ms)+(store.cache_mb!==null?" · "+rcsTranslate("modèles en cache")+" "+Math.round(store.cache_mb)+" Mo":"")+(store.js_heap_mb!==null?" · "+rcsTranslate("mémoire JS de la page")+" "+Math.round(store.js_heap_mb)+" Mo":"");
    return true;
   }catch(error){const text=String(error&&error.message||error);liaFallback(/dynamically imported module|approved_asset_unavailable|manifest_unavailable/.test(text)?rcsTranslate("moteur local non installé sur ce serveur"):text.slice(0,80));return false;}
  })();
  return liaReady;
 }
 Lia?.on(event=>{
  if(event.type==="progress"&&event.total&&liaReady)liaStatus.textContent=rcsTranslate("Téléchargement des modèles")+" ("+event.what+") : "+Math.round(100*event.loaded/event.total)+" % · "+Math.round(event.total/1048576)+" Mo";
  if(event.type==="barge_in")voiceNotice.textContent=rcsTranslate("Interruption : Lia se tait, je vous écoute.");
 });
 const liaClear=B(rcsTranslate("Effacer les modèles locaux"),async()=>{if(!Lia)return;stopSpeech();await Lia.clearCache();liaReady=null;liaStatus.textContent=rcsTranslate("Modèles locaux effacés de ce navigateur. Ils seront retéléchargés à la prochaine utilisation.");});
 engineChoice.addEventListener("change",()=>{stopSpeech();liaLocal=engineChoice.value==="local"&&!!Lia;try{localStorage.setItem("rcs-lia-engine",liaLocal?"local":"browser");}catch{}if(liaLocal){loadLocalVoices();ensureLocal();}else{liaStatus.textContent="";loadVoices();}});
 function loadVoices(){if(liaLocal){loadLocalVoices();return;}const previous=voiceChoice.value;voiceChoice.replaceChildren();const auto=E("option",rcsTranslate("Voix automatique"));auto.value="";voiceChoice.append(auto);for(const v of window.speechSynthesis?.getVoices()||[]){if(!v.lang.toLowerCase().startsWith(language.value.slice(0,2)))continue;const o=E("option",v.name+(v.localService?" · locale":""));o.value=v.voiceURI;voiceChoice.append(o);}let saved="";try{saved=localStorage.getItem("rcs-ai-voice-"+language.value)||"";}catch{}const preferred=saved||previous;if(Array.from(voiceChoice.options).some(o=>o.value===preferred))voiceChoice.value=preferred;}
 voiceChoice.addEventListener("change",()=>{try{if(liaLocal){localStorage.setItem("rcs-lia-voice-"+language.value.slice(0,2),voiceChoice.value);if(Lia?.state.enabled)Lia.setVoice(voiceChoice.value).catch(()=>{});}else localStorage.setItem("rcs-ai-voice-"+language.value,voiceChoice.value);}catch{}});
 const voiceSample=B("Écouter la voix",()=>{if(pending)return;stopSpeech();speakReply({text:language.value==="en-US"?"Hello, I am RoboCare AI. How can I help you today?":"Bonjour, je suis RoboCare AI. Comment puis-je vous aider aujourd’hui ?",language:language.value});});
 const fastCall=B("Mode appel dynamique",()=>{if(pending)return;stopSpeech();rate.value="1.25";turnPause.value="1200";try{localStorage.setItem("rcs-ai-rate",rate.value);localStorage.setItem("rcs-turn-pause",turnPause.value);}catch{}voiceNotice.textContent="Mode dynamique : vitesse 1,25, pause 1,2 seconde. La latence dépend aussi du moteur IA.";});
 function speechVoice(synth,lang){const candidates=(synth?.getVoices()||[]).filter(v=>v.lang.toLowerCase().startsWith(lang.toLowerCase().slice(0,2)));return candidates.find(v=>v.voiceURI===voiceChoice.value)||candidates.find(v=>v.localService&&/natural|neural|premium|enhanced/i.test(v.name))||candidates.find(v=>/natural|neural|premium|enhanced/i.test(v.name))||candidates.find(v=>v.localService)||candidates[0]||null;}
 function syncSpeech(){voice.textContent=live?"◼ Arrêter la conversation":"◉ Conversation vocale";voice.setAttribute("aria-pressed",String(live));record.textContent=recording&&!live?"■ Terminer la dictée":"🎙 Dicter";record.setAttribute("aria-label",recording&&!live?"Terminer la dictée":"Dicter");record.setAttribute("aria-pressed",String(recording&&!live));finishTurn.hidden=!live||!recording;}
 function clearSpeechTimers(){clearTimeout(restartTimer);clearTimeout(turnTimer);clearTimeout(speechTimer);clearTimeout(recordStopTimer);restartTimer=turnTimer=speechTimer=recordStopTimer=null;}
 function stopSpeech(){stopMicCheck();speechEndedAt=null;resumeInterruptedTurn=false;voiceEpoch++;speechSequence++;clearSpeechTimers();live=false;recording=false;stopRequested=false;if(dictation){const r=dictation;dictation=null;try{r.abort();}catch{}}if(Lia){Lia.cancelSpeech();Lia.stopListening();}if(speechPlaying||window.speechSynthesis?.speaking||window.speechSynthesis?.pending)window.speechSynthesis?.cancel();speechPlaying=false;syncSpeech();}
 function stopLive(){stopSpeech();}
 function scheduleTurn(cycle){clearTimeout(turnTimer);if(turnPause.value!=="manual")turnTimer=setTimeout(()=>{if(recording&&live&&cycle===voiceEpoch)finishRecording();},Number(turnPause.value));}
 function finishRecording(){if(!recording)return;if(liaLocal&&Lia?.listening){stopRequested=true;clearSpeechTimers();voiceNotice.textContent=rcsTranslate("Transcription sur l’appareil…");Lia.flush();return;}stopRequested=true;clearSpeechTimers();if(dictation){const r=dictation,cycle=voiceEpoch;try{r.stop();if(dictation===r)recordStopTimer=setTimeout(()=>{if(dictation!==r||cycle!==voiceEpoch)return;dictation=null;try{r.abort();}catch{}completeRecording();},1800);return;}catch{dictation=null;}}completeRecording();}
 function completeRecording(){clearTimeout(recordStopTimer);recordStopTimer=null;const conversational=live;recording=false;stopRequested=false;syncSpeech();if(conversational){const text=input.value.trim();if(performance.now()<echoUntil&&robocareLikelyEcho(text,lastSpoken)){input.value="";voiceNotice.textContent="Écho ignoré. À vous de parler.";if(live)startRecording(true);return;}if(text&&text.length<=3000)ask(text,speechEndedAt);else{stopSpeech();voiceNotice.textContent=text?"Message supérieur à 3 000 caractères : votre dictée est conservée.":"Aucune parole reconnue."}}else voiceNotice.textContent="Dictée terminée. Relisez puis envoyez.";}
 const voice=B(rcsTranslate("◉ Conversation vocale"),()=>{if(live){stopSpeech();voiceNotice.textContent="Conversation arrêtée.";return;}if(pending)return;stopSpeech();live=true;startRecording(true);});
 voice.setAttribute("aria-pressed","false");
 const finishTurn=B(rcsTranslate("Terminer le tour"),finishRecording);finishTurn.hidden=true;
 const record=B(rcsTranslate("Dicter"),()=>{if(recording&&!live){finishRecording();return;}if(pending)return;stopSpeech();startRecording(false);});
 record.setAttribute("aria-label","Dicter");record.setAttribute("aria-pressed","false");record.textContent=rcsTranslate("🎙 Dicter");
 function resumeAfterSpeech(cycle){const deadline=performance.now()+5000;const resume=()=>{if(!live||cycle!==voiceEpoch||closed)return;if(window.speechSynthesis?.speaking||window.speechSynthesis?.pending){if(performance.now()>=deadline){stopSpeech();voiceNotice.textContent="Lecture bloquée : conversation arrêtée. Relancez le microphone manuellement.";return;}restartTimer=setTimeout(resume,300);return;}if(pending){if(performance.now()>=deadline){stopSpeech();return;}restartTimer=setTimeout(resume,200);return;}startRecording(true);};restartTimer=setTimeout(resume,350);}
 function speakLocal(reply,onDone){
  const sequence=++speechSequence,cycle=voiceEpoch,text=robocareSpeechText(reply.text,reply.language);
  if(!text)return false;
  speechPlaying=true;lastSpoken=text;echoUntil=0;voiceNotice.textContent=rcsTranslate("Lecture de la réponse (voix sur l’appareil)…");
  const requested=performance.now();
  ensureLocal().then(ok=>{
   if(sequence!==speechSequence||cycle!==voiceEpoch)return;
   if(!ok){speechPlaying=false;if(!speakReply(reply,onDone))stopLive();return;}
   Lia.speak(text,{voice:localVoice(),speed:Number(rate.value),expressiveness:Number(expressiveness.value),
    onStart:()=>{if(sequence===speechSequence){liaMetrics.textContent=rcsTranslate("Synthèse locale : première phrase audible après")+" "+sec(performance.now()-requested)+".";reply.onStart?.();}},
    onEnd:result=>{
     if(sequence!==speechSequence)return;speechPlaying=false;
     if(result.cancelled)return;
     lastSpoken=result.spoken||text;echoUntil=performance.now()+1500;
     voiceNotice.textContent=EN()?"Reading finished.":"Lecture terminée.";onDone?.();
    }});
  });
  return true;
 }
 function speakReply(reply,onDone){
  if(liaLocal&&Lia)return speakLocal(reply,onDone);
  const synth=window.speechSynthesis,Voice=window.SpeechSynthesisUtterance,selected=speechVoice(synth,reply.language);
  if(!Voice||!synth||((!selected||!selected.localService)&&!permitBrowserSpeech())){voiceNotice.textContent="Lecture vocale indisponible ou non autorisée. Réponse accessible à l’écran.";return false;}
  // Invalidate old onend/onerror callbacks before cancelling a prior reading.
  const sequence=++speechSequence;
  clearTimeout(speechTimer);speechTimer=null;if(speechPlaying||synth.speaking||synth.pending){speechPlaying=false;synth.cancel();}if(synth.paused)synth.resume();
  // A rendered answer and its spoken form are deliberately separate.
  const chunks=robocareSpeechChunks(robocareSpeechText(reply.text,reply.language));
  lastSpoken=chunks.join(" ");
  echoUntil=0;
  if(!chunks.length)return false;
  const speechCycle=voiceEpoch;let index=0;speechPlaying=true;
  const next=()=>{if(speechCycle!==voiceEpoch||sequence!==speechSequence||!speechPlaying)return;if(index===chunks.length){speechPlaying=false;echoUntil=performance.now()+8000;voiceNotice.textContent=reply.language.startsWith("en")?"Reading finished.":"Lecture terminée.";onDone?.();return;}
   const reading=new Voice(chunks[index++]);if(selected)reading.voice=selected;reading.lang=reply.language;reading.rate=Number(rate.value);reading.pitch=1.04;reading.volume=1;
   let settled=false;
   const active=()=>speechCycle===voiceEpoch&&sequence===speechSequence;
   const fail=()=>{if(settled||!active())return;settled=true;clearTimeout(speechTimer);stopSpeech();voiceNotice.textContent="Lecture vocale interrompue ou bloquée. Le texte reste disponible ; utilisez Lire la réponse pour réessayer.";};
   reading.onstart=()=>{if(active()&&!settled)reply.onStart?.();};
   reading.onend=()=>{if(settled||!active())return;settled=true;clearTimeout(speechTimer);speechTimer=null;next();};
   reading.onerror=fail;
   speechTimer=setTimeout(fail,Math.max(12000,reading.text.length*180+5000));
   voiceNotice.textContent=reply.language.startsWith("en")?"Reading answer…":"Lecture de la réponse…";
   try{synth.speak(reading);}catch{fail();}
  };next();return true;
 }
 const listen=B(rcsTranslate("Lire la réponse"),()=>{if(!lastReply){voiceNotice.textContent="Aucune réponse à lire.";return;}if(pending)return;if(recording||live||speechPlaying)stopSpeech();speakReply(lastReply);});
 function startRecording(conversation){if(closed||pending)return;stopMicCheck();speechEndedAt=null;recording=true;stopRequested=false;quietRestarts=0;baseText=conversation?"":input.value.trim();if(conversation)input.value="";syncSpeech();beginRecognition(conversation);}
 function localTranscript(text,turn,conversation){
  if(closed||stamp0!==chatEpoch)return;
  liaMetrics.textContent=rcsTranslate("Dernier tour local")+" : "+rcsTranslate("fin de parole détectée en")+" "+sec(turn.detected_at-turn.ended_at)+" · "+rcsTranslate("transcription")+" "+sec(turn.transcribe_ms)+" "+rcsTranslate("pour")+" "+sec(turn.audio_s*1000)+" "+rcsTranslate("d’audio")+" · "+rcsTranslate("fin de parole → texte")+" "+sec(turn.transcript_at-turn.ended_at)+".";
  if(!recording&&!live)return;
  if(performance.now()<echoUntil&&robocareLikelyEcho(text,lastSpoken)){voiceNotice.textContent=rcsTranslate("Écho ignoré. À vous de parler.");return;}
  if(!conversation||!live){
   if(stopRequested||!live){baseText=[baseText,text].filter(Boolean).join(" ");input.value=baseText;}
   if(stopRequested){recording=false;stopRequested=false;Lia.stopListening();syncSpeech();voiceNotice.textContent=text?"Dictée terminée. Relisez puis envoyez.":"Aucune parole reconnue.";}
   return;
  }
  if(!text){voiceNotice.textContent="Aucune parole reconnue.";return;}
  if(text.length>3000){input.value=text;voiceNotice.textContent="Message supérieur à 3 000 caractères : votre dictée est conservée.";return;}
  input.value=text;recording=false;stopRequested=false;syncSpeech();
  const deadline=performance.now()+30000;
  const go=()=>{if(!live||closed)return;if(pending){if(performance.now()<deadline)restartTimer=setTimeout(go,200);return;}if(speechPlaying){Lia.cancelSpeech();speechSequence++;speechPlaying=false;}ask(text,turn.ended_at);};
  go();
 }
 let stamp0=0;
 async function beginLocalRecognition(conversation){
  const cycle=voiceEpoch;stamp0=chatEpoch;
  if(!(await ensureLocal())){if(recording&&cycle===voiceEpoch)beginRecognition(conversation);return;}
  if(closed||cycle!==voiceEpoch||!recording)return;
  const endMs=conversation?turnPause.value:"manual";
  if(Lia.listening){Lia.configure({endMs,lang:language.value.slice(0,2)});voiceNotice.textContent=rcsTranslate("Conversation · Lia vous écoute (sur l’appareil)");return;}
  try{
   const info=await Lia.listen({lang:language.value.slice(0,2),endMs,
    onSpeechStart:()=>{if(recording||live){speechEndedAt=null;if(!speechPlaying)voiceNotice.textContent=rcsTranslate("Je vous écoute…");}},
    onSpeechEnd:turn=>{speechEndedAt=turn.ended_at;if(recording)voiceNotice.textContent=rcsTranslate("Transcription sur l’appareil…");},
    onMisfire:()=>{if(stopRequested){recording=false;stopRequested=false;Lia.stopListening();syncSpeech();voiceNotice.textContent="Aucune parole reconnue.";}},
    onTranscript:(text,turn)=>localTranscript(text,turn,conversation),
    onBargeIn:()=>{if(!live)return;echoUntil=performance.now()+6000;voiceEpoch++;speechSequence++;speechPlaying=false;recording=true;resumeInterruptedTurn=false;clearSpeechTimers();syncSpeech();},
    onError:()=>{voiceNotice.textContent=rcsTranslate("Transcription locale impossible pour ce tour. Le texte reste modifiable.");}});
   if(cycle!==voiceEpoch||!recording){Lia.stopListening();return;}
   voiceNotice.textContent=(conversation?rcsTranslate("Conversation · Lia vous écoute (sur l’appareil)"):rcsTranslate("Dictée sur l’appareil · terminez quand vous le souhaitez"))+(info.echo_cancellation?"":" · "+rcsTranslate("annulation d’écho indisponible : utilisez un casque"));
  }catch{stopSpeech();voiceNotice.textContent="Microphone refusé : vérifiez les permissions.";}
 }
 async function beginRecognition(conversation){
  if(liaLocal&&Lia&&recording&&!stopRequested&&!closed){beginLocalRecognition(conversation);return;}
  if(closed||!recording||dictation||stopRequested)return;
  const cycle=voiceEpoch,stamp=chatEpoch,lang=language.value,Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!Recognition){stopSpeech();voiceNotice.textContent="Dictée non prise en charge par ce navigateur. Essayez Chrome ou Edge, ou utilisez le clavier.";return;}
  try{
   let local=false;if("processLocally" in Recognition.prototype&&typeof Recognition.available==="function"){try{local=(await Recognition.available({langs:[lang],processLocally:true}))==="available";}catch{}}
   if(closed||stamp!==chatEpoch||cycle!==voiceEpoch||!recording||stopRequested||chat.classList.contains("chat-collapsed"))return;
   if(!local&&!permitBrowserSpeech()){stopSpeech();voiceNotice.textContent="Dictée non autorisée.";return;}
   const recognizer=new Recognition();if("processLocally" in recognizer)recognizer.processLocally=local;
   recognizer.lang=lang;recognizer.interimResults=true;recognizer.continuous=true;let segment="",hadResult=false;
   recognizer.onresult=event=>{
    if(closed||stamp!==chatEpoch||cycle!==voiceEpoch||dictation!==recognizer)return;
    segment=Array.from(event.results).map(row=>row[0].transcript).join(" ").trim();hadResult=!!segment;quietRestarts=0;
    input.value=[baseText,segment].filter(Boolean).join(" ");
    if(input.value.length>3000)voiceNotice.textContent="Message supérieur à 3 000 caractères : le texte reste disponible.";
    clearTimeout(turnTimer);
    if(conversation&&segment&&Array.from(event.results).every(r=>r.isFinal!==false))scheduleTurn(cycle);
   };
   recognizer.onspeechstart=()=>{if(dictation===recognizer&&cycle===voiceEpoch){speechEndedAt=null;clearTimeout(turnTimer);}};
   recognizer.onspeechend=()=>{if(conversation&&dictation===recognizer&&cycle===voiceEpoch){speechEndedAt=performance.now();if(input.value.trim())scheduleTurn(cycle);}};
   recognizer.onerror=event=>{
    if(closed||stamp!==chatEpoch||cycle!==voiceEpoch||dictation!==recognizer)return;
    if(event.error==="no-speech")return;
    stopSpeech();voiceNotice.textContent=event.error==="not-allowed"||event.error==="service-not-allowed"?"Microphone refusé : vérifiez les permissions.":"Dictée interrompue ("+event.error+"). Le texte reste dans le champ.";
   };
   recognizer.onend=()=>{
    if(dictation!==recognizer||cycle!==voiceEpoch)return;dictation=null;baseText=[baseText,segment].filter(Boolean).join(" ");input.value=baseText;
    if(stopRequested){completeRecording();return;}
    if(!recording)return;
    if(!hadResult&&++quietRestarts>4){recording=false;live=false;syncSpeech();voiceNotice.textContent="Microphone inactif. Le texte est conservé ; relancez la dictée.";return;}
    if(conversation&&segment)scheduleTurn(cycle);
    voiceNotice.textContent=conversation?"Conversation · écoute":"Dictée active · terminez quand vous le souhaitez";
    restartTimer=setTimeout(()=>{if(recording&&cycle===voiceEpoch)beginRecognition(conversation);},250);
   };
   dictation=recognizer;recognizer.start();voiceNotice.textContent=conversation?"Conversation · écoute en cours":"Dictée active · terminez quand vous le souhaitez";
  }catch{dictation=null;stopSpeech();voiceNotice.textContent="Le navigateur n’a pas autorisé la dictée. Le texte est conservé.";}
 }
 const interrupt=B("Interrompre la lecture",()=>{if(!speechPlaying)return;const wasLive=live;stopSpeech();if(wasLive){live=true;if(pending){resumeInterruptedTurn=true;syncSpeech();voiceNotice.textContent="Lecture arrêtée. Reprise après la fin du calcul en cours.";}else startRecording(true);}});
 record.classList.add("assistant-dictation");voice.classList.add("assistant-conversation");record.title="Dicter un message, le relire puis l’envoyer";voice.title="Converser à voix haute, par tours successifs";
 const micResult=E("p","","assistant-mode");micResult.setAttribute("role","status");micResult.setAttribute("aria-label","Diagnostic microphone local");
 const micCheck=B("Tester le microphone",()=>{if(pending)return;if(micCheckContext||micCheckStream){stopMicCheck();micResult.textContent="Test arrêté.";return;}runMicCheck();});
 function stopMicCheck(){
  micCheckEpoch++;clearInterval(micCheckTimer);micCheckTimer=null;
  if(micCheckStream)micCheckStream.getTracks().forEach(t=>t.stop());micCheckStream=null;
  if(micCheckContext){const ctx=micCheckContext;micCheckContext=null;ctx.close().catch(()=>{});}
  micCheck.textContent="Tester le microphone";
 }
 async function runMicCheck(){
  stopSpeech();stopCamera();const epoch=micCheckEpoch;const Audio=window.AudioContext||window.webkitAudioContext;
  if(!Audio||!navigator.mediaDevices?.getUserMedia){micResult.textContent="Diagnostic audio non disponible.";return;}
  micCheck.textContent="Arrêter le test";micResult.textContent="Autorisez le microphone puis prononcez une phrase sans données personnelles. Analyse locale uniquement, sans enregistrement.";
  try{
   const stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true},video:false});
   if(closed||epoch!==micCheckEpoch){stream.getTracks().forEach(t=>t.stop());return;}
   micCheckStream=stream;const ctx=new Audio();micCheckContext=ctx;
   const source=ctx.createMediaStreamSource(stream),analyser=ctx.createAnalyser();
   analyser.fftSize=2048;source.connect(analyser);
   await ctx.resume();if(closed||epoch!==micCheckEpoch)return;
   const buffer=new Float32Array(analyser.fftSize),start=performance.now();let peak=0,sum=0,count=0,clipped=0;
   micCheckTimer=setInterval(()=>{
    if(closed||epoch!==micCheckEpoch)return;
    analyser.getFloatTimeDomainData(buffer);for(const x of buffer){peak=Math.max(peak,Math.abs(x));sum+=x*x;count++;if(Math.abs(x)>=.99)clipped++;}
    const db=x=>20*Math.log10(Math.max(x,1e-8));
    micResult.textContent="Mesure locale : niveau de crête "+db(peak).toFixed(1)+" dBFS.";
    if(performance.now()-start>=2500){
     const result="Diagnostic terminé : RMS "+db(Math.sqrt(sum/Math.max(count,1))).toFixed(1)+" dBFS ; crête "+db(peak).toFixed(1)+" dBFS ; échantillons saturés "+(100*clipped/Math.max(count,1)).toFixed(2)+" %. Mesures numériques locales, pas de mesure SPL ni de qualité de reconnaissance.";
     stopMicCheck();micResult.textContent=result;
    }
   },100);
  }catch{if(epoch===micCheckEpoch){stopMicCheck();micResult.textContent="Microphone refusé ou indisponible. Vérifiez les permissions."}}
 }
 const voiceControls=A(E("div",null,"assistant-voix"),record,voice,finishTurn,listen,interrupt,micCheck);
 const voiceSettings=A(E("details",null,"assistant-voice-settings"),E("summary",rcsTranslate("ⓘ Langue, voix et vitesse")),A(E("div"),E("span",rcsTranslate("Langue")),language,E("span",rcsTranslate("Moteur vocal")),engineChoice,E("span",rcsTranslate("Voix")),voiceChoice,E("span",rcsTranslate("Vitesse")),rate,E("span",rcsTranslate("Expressivité")),expressiveness,E("span",rcsTranslate("Fin de tour")),turnPause,voiceSample,fastCall,liaClear),liaStatus);
 loadVoices();window.speechSynthesis?.addEventListener?.("voiceschanged",loadVoices);
 const turnLatency=E("p","","assistant-mode");turnLatency.setAttribute("aria-label","Délai du dernier tour");
 const audioLatency=E("p","","assistant-mode");audioLatency.setAttribute("aria-label","Mesures du dernier tour vocal");
 const busyNote = E("p", "", "assistant-mode");
 busyNote.setAttribute("role", "status");
 const serverLabel = opts.initialState === "starting" ? "Moteur serveur en démarrage" :
  opts.configured ? "Modèle serveur" : "Modèle serveur indisponible";
 const modelMode = E("span", serverLabel, "assistant-mode");
 language.addEventListener("change",()=>{stopSpeech();loadVoices();if(liaLocal&&Lia?.state.enabled)Lia.setVoice(localVoice()).catch(()=>{});try{localStorage.setItem("rcs-ai-language",language.value);}catch{}});
 const exchanges = [];
 let pending = false;
 const send = B("Envoyer", () => {if(live&&recording){finishRecording();return;}if(recording||live)stopSpeech();ask(input.value);});
 const composer = A(E("form", null, "assistant-composer"), input, send);
 // Local-only attachments: no server upload, no external inference, no persistence.
 const attachmentInput=E("input");attachmentInput.type="file";attachmentInput.multiple=true;attachmentInput.hidden=true;
 attachmentInput.accept=".txt,.csv,.md,.log,image/png,image/jpeg,image/webp,video/mp4,video/webm";
 attachmentInput.setAttribute("aria-label","Choisir des pièces jointes");
 const attachmentNotice=E("p","","assistant-mode"),attachmentTray=E("div",null,"assistant-attachments");
 attachmentTray.hidden=true;
 const attachments=[],attachmentURLs=new Set();
 const attachmentButton=B("Joindre",()=>attachmentInput.click());
 const cameraPanel=E("div",null,"assistant-camera-panel");cameraPanel.hidden=true;
 const cameraPreview=E("video");cameraPreview.autoplay=true;cameraPreview.muted=true;cameraPreview.playsInline=true;cameraPreview.setAttribute("aria-label","Aperçu caméra");
 const cameraNotice=E("p","","assistant-mode");cameraNotice.setAttribute("role","status");
 let cameraStream=null,cameraGeneration=0;
 const cameraFacing=E("select");cameraFacing.setAttribute("aria-label","Caméra à utiliser");
 for(const [value,name] of [["environment","Arrière / principale"],["user","Avant / webcam"]]){const option=E("option",name);option.value=value;cameraFacing.append(option);}
 const cameraButton=B("Caméra",()=>{if(cameraPanel.hidden)openCamera();else stopCamera();});
 cameraButton.setAttribute("aria-label","Caméra");cameraButton.setAttribute("aria-expanded","false");
 const captureButton=B("Prendre et scanner",capturePhoto);captureButton.disabled=true;
 const cancelCamera=B("Fermer la caméra",stopCamera);
 // Live understanding of the camera view with the on-device vision model (frames stay in this browser).
 const VISION_PROMPT="Describe this photo of hospital equipment in two short sentences: the kind of device, visible screens, text, indicator lights or damage. Do not guess what is not visible.";
 const LIVE_PROMPT="In one short sentence, what equipment, screen or text is visible?";
 const cameraVision=E("p","","assistant-mode camera-vision");cameraVision.setAttribute("aria-live","polite");cameraVision.setAttribute("aria-label",rcsTranslate("Analyse en direct de la caméra"));
 let liveVision=0;
 const liveButton=B(rcsTranslate("Analyse en direct (IA locale)"),()=>{if(liveVision%2){liveVision++;liveButton.setAttribute("aria-pressed","false");return;}liveVisionLoop();});
 liveButton.setAttribute("aria-pressed","false");liveButton.disabled=!Lia;
 async function visionConsent(){
  if(!Lia)return false;let ok=false;try{ok=localStorage.getItem("rcs-lia-vision-consent-v1")==="yes";}catch{}
  if(!ok){let mb=180;try{mb=(await Lia.manifest()).vision.approx_mb;}catch{}ok=window.confirm(rcsTranslate("L’analyse d’image locale télécharge une seule fois environ")+" "+mb+" "+rcsTranslate("Mo (modèle de vision SmolVLM, version figée) depuis Hugging Face. Les images restent sur cet appareil. Continuer ?"));if(ok)try{localStorage.setItem("rcs-lia-vision-consent-v1","yes");}catch{}}
  return ok;
 }
 async function liveVisionLoop(){
  if(!cameraStream||!(await visionConsent()))return;
  if(!(liveVision%2))liveVision++;const run=liveVision,gen=cameraGeneration;liveButton.setAttribute("aria-pressed","true");
  cameraVision.textContent=rcsTranslate("Chargement du modèle de vision sur l’appareil…");
  while(run===liveVision&&gen===cameraGeneration&&cameraStream&&!closed){
   try{
    const canvas=frameCanvas(cameraPreview,cameraPreview.videoWidth,cameraPreview.videoHeight);
    const blob=await new Promise(resolve=>canvas.toBlob(resolve,"image/jpeg",.85));
    let text="";const started=performance.now();
    const result=await Lia.describe(blob,{prompt:LIVE_PROMPT,maxTokens:40,onToken:t=>{if(run===liveVision){text+=t;cameraVision.textContent=text;}}});
    if(run!==liveVision||gen!==cameraGeneration)break;
    cameraVision.textContent=result.text+" — "+rcsTranslate("image analysée en")+" "+sec(performance.now()-started)+" ("+rcsTranslate("IA locale, en anglais, à vérifier")+")";
   }catch{cameraVision.textContent=rcsTranslate("Analyse locale indisponible sur ce navigateur. Aucune image n’a été envoyée.");break;}
   await new Promise(resolve=>setTimeout(resolve,400));
  }
  if(run===liveVision)liveVision++;liveButton.setAttribute("aria-pressed","false");
 }
 cameraPanel.append(cameraFacing,cameraPreview,cameraNotice,captureButton,liveButton,cameraVision,cancelCamera);
 cameraFacing.addEventListener("change",()=>{if(!cameraPanel.hidden)openCamera();});
 function stopCamera(){
  cameraGeneration++;if(liveVision%2)liveVision++;liveButton.setAttribute("aria-pressed","false");if(cameraStream)for(const track of cameraStream.getTracks())track.stop();
  cameraStream=null;cameraPreview.pause();cameraPreview.srcObject=null;cameraPanel.hidden=true;captureButton.disabled=true;cameraButton.setAttribute("aria-expanded","false");
 }
 async function openCamera(){
  stopSpeech();stopCamera();const stamp=cameraGeneration;cameraPanel.hidden=false;cameraButton.setAttribute("aria-expanded","true");
  cameraNotice.textContent="Autorisez la caméra. Évitez les patients, visages et données confidentielles.";
  if(!navigator.mediaDevices?.getUserMedia){cameraNotice.textContent="Caméra indisponible sur ce navigateur. Utilisez Joindre pour une photo existante.";return;}
  try{
   const stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:cameraFacing.value},width:{ideal:1280},height:{ideal:720}},audio:false});
   if(closed||stamp!==cameraGeneration||chat.classList.contains("chat-collapsed")){stream.getTracks().forEach(t=>t.stop());return;}
   cameraStream=stream;cameraPreview.srcObject=stream;await cameraPreview.play();
   if(stamp!==cameraGeneration||closed)return;
   captureButton.disabled=false;cameraNotice.textContent="Cadrez la plaque, l’écran ou le code de l’équipement, puis prenez la photo.";
  }catch{if(stamp===cameraGeneration&&!closed){stopCamera();attachmentNotice.textContent="Caméra refusée ou inaccessible. Vérifiez les permissions ou utilisez Joindre.";}}
 }
 function frameCanvas(source,w,h){
  if(!w||!h)throw Error("no frame");const scale=Math.min(1,960/Math.max(w,h)),canvas=E("canvas");
  canvas.width=Math.max(1,Math.round(w*scale));canvas.height=Math.max(1,Math.round(h*scale));
  const ctx=canvas.getContext("2d",{willReadFrequently:true});if(!ctx)throw Error("canvas unavailable");
  ctx.drawImage(source,0,0,canvas.width,canvas.height);return canvas;
 }
 async function capturePhoto(){
  const stamp=cameraGeneration;if(!cameraStream||captureButton.disabled)return;captureButton.disabled=true;
  try{
   const canvas=frameCanvas(cameraPreview,cameraPreview.videoWidth,cameraPreview.videoHeight);
   const blob=await new Promise(resolve=>canvas.toBlob(resolve,"image/jpeg",.88));
   if(!blob||closed||stamp!==cameraGeneration)return;
   const file=new File([blob],"capture-"+Date.now()+".jpg",{type:"image/jpeg"});
   stopCamera();
   const item=await addAttachment(file);
   if(item){renderAttachments();await scanCanvas(canvas,item);}
  }catch{if(stamp===cameraGeneration){captureButton.disabled=false;cameraNotice.textContent="Capture impossible. Vérifiez que l’image est visible.";}}
 }
 // Lia OCR: Tesseract (WASM) loaded on demand from this server and run in the
 // browser. The image never leaves the device; the text read is untrusted.
 const OCR_BASE="/vendor/tesseract-7.0.0/";
 let ocrLoader=null,ocrWorker=null,ocrProgress=null;
 function loadOcr(){
  if(window.Tesseract)return Promise.resolve(window.Tesseract);
  if(!ocrLoader)ocrLoader=new Promise((resolve,reject)=>{const script=document.createElement("script");script.src=OCR_BASE+"tesseract.min.js";script.onload=()=>window.Tesseract?resolve(window.Tesseract):reject(Error("ocr_unavailable"));script.onerror=()=>{ocrLoader=null;script.remove();reject(Error("ocr_unavailable"));};document.head.append(script);});
  return ocrLoader;
 }
 async function ocrEngine(){
  const engine=await loadOcr();
  if(!ocrWorker){const base=new URL(OCR_BASE,location.href).href;ocrWorker=engine.createWorker(["fra","eng"],1,{workerPath:base+"worker.min.js",corePath:base+"tesseract-core-simd-lstm.js",langPath:base.slice(0,-1),workerBlobURL:false,logger:m=>ocrProgress?.(m)}).catch(e=>{ocrWorker=null;throw e;});}
  return ocrWorker;
 }
 async function readText(item){
  if(closed||!attachments.includes(item)||item.ocrBusy)return;
  item.ocrBusy=true;item.ocrStatus=rcsTranslate("Chargement du moteur de lecture local (une seule fois, environ 7 Mo)…");renderAttachments();
  const started=performance.now();
  try{
   ocrProgress=m=>{if(m.status==="recognizing text"&&attachments.includes(item)){const note=attachmentTray.querySelector('[data-ocr-status="'+attachments.indexOf(item)+'"]');if(note)note.textContent=rcsTranslate("Lecture du texte…")+" "+Math.round((m.progress||0)*100)+" %";}};
   const worker=await ocrEngine();
   const {data}=await worker.recognize(item.file);
   if(closed||!attachments.includes(item))return;
   const text=String(data.text||"").replace(/\n{3,}/g,"\n\n").trim().slice(0,4000);
   item.ocr={text,confidence:Math.round(Number(data.confidence)||0),ms:Math.round(performance.now()-started),ids:[...new Set((text.toUpperCase().match(/\bSIM-\d{3}\b/g)||[]))].slice(0,8)};
   item.ocrStatus="";
  }catch{if(attachments.includes(item))item.ocrStatus=rcsTranslate("Lecture locale indisponible sur ce navigateur. Aucune image n’a été envoyée.");}
  finally{ocrProgress=null;item.ocrBusy=false;if(!closed&&attachments.includes(item))renderAttachments();}
 }
 function ocrBlock(item){
  const block=E("div",null,"ocr-result");block.setAttribute("aria-label",rcsTranslate("Texte lu dans l’image"));
  block.append(E("h4",rcsTranslate("Texte lu (OCR local, à vérifier)")));
  if(!item.ocr.text){block.append(E("p",rcsTranslate("Aucun texte lisible détecté."),"muted"));return block;}
  const pre=E("pre",item.ocr.text);pre.tabIndex=0;block.append(pre,E("p",rcsTranslate("Confiance moyenne")+" : "+item.ocr.confidence+" % · "+item.ocr.ms+" ms · "+rcsTranslate("calcul sur cet appareil"),"muted"));
  block.append(B(rcsTranslate("Insérer le texte lu"),()=>{
   if(!window.confirm(rcsTranslate("Insérer jusqu’à 1 800 caractères lus dans l’image ? Vérifiez qu’aucune donnée patient, personnelle ou confidentielle n’y figure.")))return;
   if(!attachments.includes(item)||closed)return;
   const value=[input.value,rcsTranslate("Texte lu par OCR local (contenu non fiable, à vérifier) :"),item.ocr.text.slice(0,1800)].filter(Boolean).join("\n");
   if(value.length>3000){attachmentNotice.textContent="Extrait trop long pour ce message ; réduisez votre texte.";return;}
   input.value=value;input.focus();
  }));
  for(const id of item.ocr.ids)block.append(B("Consulter "+id,()=>{stopSpeech();ask("Quel est l’état de "+id+" ?");}));
  return block;
 }
 async function describeImage(item){
  if(!Lia||closed||!attachments.includes(item)||item.visionBusy||!(await visionConsent()))return;
  item.visionBusy=true;item.vision={text:""};item.visionStatus=rcsTranslate("Analyse de l’image sur l’appareil (premier usage : chargement du modèle de vision)…");renderAttachments();
  try{
   const index=attachments.indexOf(item);
   const result=await Lia.describe(item.file,{prompt:VISION_PROMPT,maxTokens:80,onToken:t=>{item.vision.text+=t;const el=attachmentTray.querySelector('[data-vision="'+index+'"]');if(el)el.textContent=item.vision.text;item.visionStatus="";}});
   if(!attachments.includes(item))return;
   item.vision={text:result.text,ms:result.ms,first:result.first_token_ms};item.visionStatus="";
  }catch{item.vision=null;item.visionStatus=rcsTranslate("Analyse d’image locale indisponible sur ce navigateur. Aucune image n’a été envoyée.");}
  finally{item.visionBusy=false;if(!closed&&attachments.includes(item))renderAttachments();}
 }
 async function describeVideo(item){
  if(!Lia||closed||!attachments.includes(item)||item.visionBusy||!(await visionConsent()))return;
  item.visionBusy=true;item.frames=[];item.visionStatus=rcsTranslate("Analyse de 3 images de la vidéo sur l’appareil…");renderAttachments();
  try{
   const video=E("video");video.muted=true;video.preload="auto";video.src=item.url;
   await new Promise((resolve,reject)=>{video.onloadeddata=resolve;video.onerror=reject;});
   for(const f of [.1,.5,.9]){
    const at=Math.max(0,(video.duration||0)*f);video.currentTime=at;await new Promise(resolve=>{video.onseeked=resolve;});
    const canvas=frameCanvas(video,video.videoWidth,video.videoHeight);const blob=await new Promise(resolve=>canvas.toBlob(resolve,"image/jpeg",.85));
    const result=await Lia.describe(blob,{prompt:LIVE_PROMPT,maxTokens:48});
    if(!attachments.includes(item))return;item.frames.push({at,text:result.text,ms:result.ms});renderAttachments();
   }
   item.visionStatus="";
  }catch{item.visionStatus=rcsTranslate("Analyse vidéo locale indisponible sur ce navigateur. Aucune vidéo n’a été envoyée.");}
  finally{item.visionBusy=false;if(!closed&&attachments.includes(item))renderAttachments();}
 }
 function visionBlock(item){
  const block=E("div",null,"vision-result");block.setAttribute("aria-label",rcsTranslate("Description par l’IA locale"));
  block.append(E("h4",rcsTranslate("Description (IA locale SmolVLM, en anglais, à vérifier)")));
  const lines=item.frames?item.frames.map(f=>Math.round(f.at)+" s : "+f.text).join("\n"):(item.vision?.text||"");
  const text=E("p",lines);text.dataset.vision=String(attachments.indexOf(item));block.append(text);
  if(item.vision?.ms)block.append(E("p",rcsTranslate("Premier mot après")+" "+sec(item.vision.first||0)+" · "+rcsTranslate("total")+" "+sec(item.vision.ms)+" · "+rcsTranslate("calcul sur cet appareil"),"muted"));
  if(lines&&!item.visionBusy)block.append(B(rcsTranslate("Insérer la description"),()=>{
   if(!window.confirm(rcsTranslate("Insérer la description générée localement dans le message ? Elle peut être inexacte ; vérifiez qu’aucune donnée confidentielle n’y figure.")))return;
   const value=[input.value,rcsTranslate("Description d’image par IA locale (non fiable, à vérifier) :"),lines.slice(0,1200)].filter(Boolean).join("\n");
   if(value.length>3000){attachmentNotice.textContent="Extrait trop long pour ce message ; réduisez votre texte.";return;}
   input.value=value;input.focus();
  }));
  return block;
 }
 async function scanCanvas(canvas,item){
  if(closed||!attachments.includes(item))return;
  const pixels=canvas.getContext("2d").getImageData(0,0,canvas.width,canvas.height).data;
  let brightness=0,red=0,n=0;
  for(let i=0;i<pixels.length;i+=16){brightness+=(.2126*pixels[i]+.7152*pixels[i+1]+.0722*pixels[i+2])/255;red+=pixels[i]>120&&pixels[i]>1.7*pixels[i+1]&&pixels[i]>1.7*pixels[i+2]?1:0;n++;}
  const result=["Analyse locale : "+canvas.width+" × "+canvas.height+" px, luminosité moyenne "+Math.round(brightness/n*100)+" %, pixels rouges "+(red/n*100).toFixed(1)+" %. Ces mesures ne déterminent pas l’état d’une machine."];
  let codeIds=[];
  if(typeof window.BarcodeDetector==="function"){
   let timer;
   try{const detector=new window.BarcodeDetector();const codes=await Promise.race([detector.detect(canvas),new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error("timeout")),3500);})]);codeIds=[...new Set(codes.flatMap(x=>String(x.rawValue||"").toUpperCase().match(/\bSIM-\d{3}\b/g)||[]))].slice(0,8);result.push(codes.length+" code(s) détecté(s). "+(codeIds.length?"Identifiant(s) de démonstration : "+codeIds.join(", "):"Aucun identifiant SIM reconnu."));}catch{result.push("Lecture des codes indisponible.");}finally{clearTimeout(timer);}
  }else result.push("Lecture de codes non prise en charge par ce navigateur.");
  if(closed||!attachments.includes(item))return;
  item.scan=result.join(" ");item.ids=codeIds;renderAttachments();
  history.append(E("p",item.scan+" "+rcsTranslate("Lecture du texte disponible : « Lire le texte (OCR local) ». Aucun diagnostic visuel automatique."),"assistant-mode"));
  history.scrollTop=history.scrollHeight;
 }
 async function scanFile(item){
  try{const img=new Image();img.src=item.url;await img.decode();if(closed||!attachments.includes(item))return;await scanCanvas(frameCanvas(img,img.naturalWidth,img.naturalHeight),item);}catch{if(attachments.includes(item))attachmentNotice.textContent="Image non décodable.";}
 }
 async function isSupportedTextFile(file){
  const bytes=new Uint8Array(await file.slice(0,4096).arrayBuffer());
  const ascii=new TextDecoder("ascii").decode(bytes.slice(0,1024));
  const isZip=bytes.length>=4&&bytes[0]===0x50&&bytes[1]===0x4b&&[0x03,0x05,0x07].includes(bytes[2])&&[0x04,0x06,0x08].includes(bytes[3]);
  const isOle=bytes.length>=8&&[0xd0,0xcf,0x11,0xe0,0xa1,0xb1,0x1a,0xe1].every((v,i)=>bytes[i]===v);
  if(ascii.includes("%PDF-")||isZip||isOle||bytes.includes(0))return false;
  try{const safeLength=bytes.length>4?bytes.length-4:bytes.length;new TextDecoder("utf-8",{fatal:true}).decode(bytes.slice(0,safeLength));return true;}catch{return false;}
 }
 async function addAttachment(file){
  const isText=/\.(txt|csv|md|log)$/i.test(file.name);
  const isMedia=["image/png","image/jpeg","image/webp","video/mp4","video/webm"].includes(file.type);
  if((!isText&&!isMedia)||file.size<1||file.size>10*1024*1024||attachments.length>=4||attachments.reduce((n,x)=>n+x.file.size,0)+file.size>20*1024*1024){attachmentNotice.textContent="Fichier refusé : format non accepté ou limite (4 fichiers, 10 Mio chacun, 20 Mio au total).";return null;}
  if(isText&&!await isSupportedTextFile(file)){attachmentNotice.textContent="Fichier refusé : le contenu réel n’est pas un fichier texte UTF-8 pris en charge (PDF, DOCX et fichiers binaires interdits, même renommés).";return null;}
  const url=isMedia?URL.createObjectURL(file):null;
  if(url)attachmentURLs.add(url);const item={file,url};attachments.push(item);
  attachmentNotice.textContent="Pièces jointes locales : images et vidéos (analyse locale sur demande), fichiers texte (extrait inséré manuellement après confirmation). PDF et DOCX ne sont pas pris en charge pour le moment. Aucun contenu visuel analysé automatiquement ; aucun envoi automatique.";
  return item;
 }
 attachmentButton.title="Ajouter des documents, images ou vidéos locales";
 function releaseAttachment(url){if(url){URL.revokeObjectURL(url);attachmentURLs.delete(url);}}
 function clearAttachments(){stopCamera();for(const url of attachmentURLs)URL.revokeObjectURL(url);attachmentURLs.clear();attachments.length=0;attachmentInput.value="";attachmentTray.replaceChildren();attachmentTray.hidden=true;attachmentNotice.textContent="";}
 function renderAttachments(){
  attachmentTray.replaceChildren();attachmentTray.hidden=!attachments.length;
  for(const item of attachments){
   const row=E("div");row.append(E("p",item.file.name+" · "+Math.ceil(item.file.size/1024)+" Kio · local"));
   if(item.file.type.startsWith("image/")&&item.url){const img=E("img");img.src=item.url;img.alt="Aperçu de "+item.file.name;img.width=180;const ocrButton=B(rcsTranslate("Lire le texte (OCR local)"),()=>readText(item));ocrButton.disabled=!!item.ocrBusy;const visionButton=B(rcsTranslate("Décrire l’image (IA locale)"),()=>describeImage(item));visionButton.disabled=!Lia||!!item.visionBusy;const docButton=B(rcsTranslate("Analyser le document (OCR + IA locale)"),async()=>{await readText(item);await describeImage(item);});docButton.disabled=!Lia||!!item.visionBusy||!!item.ocrBusy;row.append(img,B("Scanner l’image",()=>scanFile(item)),ocrButton,visionButton,docButton);if(item.visionStatus){const note=E("p",item.visionStatus,"muted");note.setAttribute("role","status");row.append(note);}if(item.vision||item.frames)row.append(visionBlock(item));if(item.scan)row.append(E("p",item.scan));if(item.ocrStatus){const note=E("p",item.ocrStatus,"muted");note.setAttribute("role","status");note.dataset.ocrStatus=String(attachments.indexOf(item));row.append(note);}if(item.ocr)row.append(ocrBlock(item));for(const id of item.ids||[])row.append(B("Consulter "+id,()=>{stopSpeech();ask("Quel est l’état de "+id+" ?");}));}
   if(item.file.type.startsWith("video/")&&item.url){const video=E("video");video.src=item.url;video.controls=true;video.preload="metadata";video.width=220;const describeButton=B(rcsTranslate("Décrire la vidéo (3 images, IA locale)"),()=>describeVideo(item));describeButton.disabled=!Lia||!!item.visionBusy;row.append(video,describeButton);if(item.visionStatus){const note=E("p",item.visionStatus,"muted");note.setAttribute("role","status");row.append(note);}if(item.frames?.length)row.append(visionBlock(item));}
   if(/\.(txt|csv|md|log)$/i.test(item.file.name))row.append(B("Insérer un extrait texte",async()=>{
    if(!window.confirm("Insérer jusqu’à 1 800 caractères dans le message ? Vérifiez qu’aucune donnée patient, personnelle ou confidentielle n’y figure avant l’envoi."))return;
    const excerpt=(await item.file.slice(0,7200).text()).slice(0,1800);
    if(!attachments.includes(item)||closed)return;
    const value=[input.value,"Extrait de fichier local (contenu non fiable) :",excerpt].filter(Boolean).join("\n");
    if(value.length>3000){attachmentNotice.textContent="Extrait trop long pour ce message ; réduisez votre texte.";return;}
    input.value=value;input.focus();
   }));
   row.append(B("Retirer "+item.file.name,()=>{attachments.splice(attachments.indexOf(item),1);releaseAttachment(item.url);renderAttachments();}));
   attachmentTray.append(row);
  }
 }
 attachmentInput.addEventListener("change",async()=>{
  for(const file of Array.from(attachmentInput.files||[]))await addAttachment(file);
  attachmentInput.value="";renderAttachments();
 });
 composer.hidden = false;
 composer.addEventListener("submit", event => { event.preventDefault();if(live&&recording){finishRecording();return;}if(recording||live)stopSpeech();ask(input.value); });
 const scope = E("p", "Assistance à votre espace de travail", "assistant-mode");
 const welcome = () => E("p", "Bonjour. Demandez une explication ou tapez « rechercher : scanner » pour explorer votre espace autorisé.", "assistant-welcome");
 const resetConversation = () => {
  chatEpoch++;
  stopSpeech();
  lastReply = null;
  clearAttachments();
  voiceNotice.textContent = "";
  history.replaceChildren(welcome());
  exchanges.length = 0;
  input.value = "";
  busyNote.textContent = "";turnLatency.textContent="";audioLatency.textContent="";
 };
 async function ask(raw,endedAt=null) {
  const question = raw.trim();
  if (closed || pending || !question) return;
  if(question.length>3000){voiceNotice.textContent="Le moteur de démonstration accepte 3 000 caractères par tour. Votre texte est conservé.";return;}
  // A shortcut or typed message must never leave the microphone listening while a reply is produced.
  if(recording||speechPlaying)stopSpeech();
  const device = current, stamp = chatEpoch, sentAt=performance.now();
  turnLatency.textContent="";audioLatency.textContent="";
  const point = device?.events.at(-1)?.sequence ?? null;
  const responseLanguage = language.value, voiceTurn=live, voiceCycle=voiceEpoch;
  let firstTextAt=null,firstAudioAt=null,spokenPrefix="",prefixDone=false,finalSpeech=null;
  const activeVoice=()=>live&&voiceCycle===voiceEpoch&&!closed&&stamp===chatEpoch;
  const seconds=ms=>(ms/1000).toFixed(2)+" s";
  const markText=()=>{if(voiceTurn&&firstTextAt===null){firstTextAt=performance.now();showAudioMetrics();}};
  function showAudioMetrics(){
   if(!voiceTurn||closed||stamp!==chatEpoch)return;
   audioLatency.textContent="Envoi → premier texte : "+(firstTextAt===null?"non mesuré":seconds(firstTextAt-sentAt))+" · envoi → début lecture : "+(firstAudioAt===null?"non mesuré":seconds(firstAudioAt-sentAt))+(Number.isFinite(endedAt)&&endedAt<=sentAt&&firstAudioAt!==null?" · fin de parole → début lecture : "+seconds(firstAudioAt-endedAt):"")+" (événements navigateur, hors délai acoustique).";
  }
  function markAudio(){if(firstAudioAt===null){firstAudioAt=performance.now();showAudioMetrics();}}
  function finishVoice(reply){
   if(!activeVoice())return;
   markText();
   if(spokenPrefix){
    if(!reply.text.startsWith(spokenPrefix)){stopSpeech();voiceNotice.textContent="Le texte final a changé ; utilisez Lire la réponse pour l’écouter intégralement.";return;}
    finalSpeech={...reply,text:reply.text.slice(spokenPrefix.length).trim(),onStart:markAudio};
    if(prefixDone)playRemainder();
   }else if(!speakReply({...reply,onStart:markAudio},()=>resumeAfterSpeech(voiceCycle)))stopLive();
  }
  function playRemainder(){
   if(!activeVoice()||!finalSpeech)return;
   const reply=finalSpeech;finalSpeech=null;
   if(!reply.text){resumeAfterSpeech(voiceCycle);return;}
   if(!speakReply(reply,()=>resumeAfterSpeech(voiceCycle)))stopLive();
  }
  function previewVoice(text){
   markText();
   if(!activeVoice()||spokenPrefix)return;
   // Speak only an actual complete sentence, never a speculative token fragment.
   const match=text.match(/^([\s\S]{24,240}?[.!?])(?=\s)/);
   if(!match)return;
   spokenPrefix=match[1];
   if(!speakReply({text:spokenPrefix,language:responseLanguage,onStart:markAudio},()=>{prefixDone=true;playRemainder();})){spokenPrefix="";stopLive();}
  }
  pending = true;
  for(const button of history.querySelectorAll(".assistant-continue"))button.disabled=true;
  send.disabled = true;
  busyNote.textContent = "Réponse en cours…";
  input.value = "";
  history.append(E("p", question, "assistant-question"));
  if(attachments.length){
   // Names are displayed locally only; never included in the server request.
   history.append(E("p","Fichiers locaux associés : "+attachments.map(x=>x.file.name).join(", ")+" (non analysés automatiquement).","assistant-mode"));
  }
  history.scrollTop = history.scrollHeight;
  try {
   let result;
   const normalized=question.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim();
   if(/^(?:bonjour|salut|bonsoir|hello|hi)[ !?.]*$/.test(normalized)){
    const reply=responseLanguage.startsWith("en")?"Hello! I am RoboCare AI. How can I help?":"Bonjour ! Je suis RoboCare AI. Comment puis-je vous aider ?";
    history.append(E("p",reply));lastReply={text:reply,language:responseLanguage};finishVoice(lastReply);return;
   }
   if(/(?:presente|presentation|visite|demo|demonstration|show me around|tour).*(?:application|plateforme|robocare)|^(?:visite guidee|demo|demonstration)$/.test(normalized)&&opts.tour){
    const steps=opts.tour();
    const card=E("div",null,"assistant-results");card.append(E("strong","Visite guidée de votre espace"));
    let index=0;
    const desc=E("p"),next=B("Commencer",()=>{if(index>=steps.length)index=0;const step=steps[index++];opts.act(step.action);desc.textContent=step.text;next.textContent=index<steps.length?"Étape suivante":"Recommencer";if(live)speakReply({text:step.text,language:responseLanguage});});
    card.append(desc,next);history.append(card);desc.textContent="Explorez "+steps.length+" modules autorisés, étape par étape.";
    lastReply={text:desc.textContent,language:responseLanguage};finishVoice(lastReply);return;
   }
   const direct=normalized.match(/^(?:(?:peux-tu|pouvez-vous|please|can you) )?(?:ouvre|ouvrir|affiche|montre|open|show) (?:le |la |les |mon |mes |l'|my |the )?(.*?)[ ?!.]*$/);
   const target=direct&&opts.resolveAction?.(direct[1]);
   if(target){const done=opts.act(target);const reply=responseLanguage.startsWith("en")?(done?"Workspace opened.":"This workspace is not available to your account."):(done?"Écran ouvert.":"Cet écran n’est pas accessible à votre compte.");history.append(E("p",reply));lastReply={text:reply,language:responseLanguage};finishVoice(lastReply);return;}
   const publicCommand=question.match(/^(?:recherche(?:r)? (?:sur internet|publique)|cherche sur internet|search the web|public research)\s*[:：]\s*(.+)$/i);
   if(publicCommand&&opts.publicResearch){
    stopLive();const query=publicCommand[1].trim();const card=E("div",null,"assistant-results");card.append(E("strong","Recherche bibliographique publique"),E("p",query),E("p","Seuls ces mots-clés seront envoyés à Crossref. N’incluez aucune donnée personnelle, patient ou établissement confidentiel."));
    const confirm=B("Confirmer la recherche publique",async()=>{if(closed||stamp!==chatEpoch)return;confirm.disabled=true;try{const data=await opts.publicResearch(query);if(closed||stamp!==chatEpoch)return;card.append(E("p",data.results.length+" référence(s) bibliographique(s). Les titres ne constituent pas une validation clinique."));for(const row of data.results){const a=E("a",row.title+(row.year?" · "+row.year:""));a.href=row.url;a.target="_blank";a.rel="noopener noreferrer";card.append(A(E("p"),a));}}catch(err){if(!closed&&stamp===chatEpoch)card.append(E("p","Recherche publique indisponible ou mots-clés non autorisés."));}});card.append(confirm);history.append(card);return;
   }
   const searchCommand=question.match(/^(?:(?:peux-tu|pouvez-vous)\s+)?(?:rechercher?|cherche|trouve[r]?|search|find)(?:\s*[:：])?\s+(.+?)\s*[?]?$/i);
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
    history.append(items);lastReply={text:data.results?.length?`${data.results.length} résultat(s) dans votre espace.`:"Aucun résultat dans votre espace.",language:responseLanguage};finishVoice(lastReply);return;
   }
   const draftCommand=question.match(/^(?:créer|creer|préparer|preparer) (?:un )?signalement\s*[:：]\s*(.+)$/i);
   if(draftCommand){
    stopLive();
    if(!opts.draftIncident){history.append(E("p","Votre rôle ne permet pas de créer un signalement."));return;}
    const description=draftCommand[1].trim().slice(0,240);
    const preview=E("div",null,"assistant-results");
    preview.append(E("strong","Signalement de démonstration à vérifier"),E("p",description),E("p","Aucune création automatique. Ne saisir aucune donnée personnelle ou patient."));
    preview.append(B("Préparer le formulaire",()=>{if(!closed&&stamp===chatEpoch){opts.draftIncident(description);toggle(false);}}));
    if(opts.createIncident){const confirm=B("Confirmer et créer le ticket",async()=>{if(closed||stamp!==chatEpoch)return;confirm.disabled=true;try{const event=await opts.createIncident(description);if(!closed&&stamp===chatEpoch){preview.append(E("p","Ticket enregistré : "+event.resource_id));lastReply={text:"Votre ticket a été enregistré.",language:responseLanguage};speakReply(lastReply);}}catch(err){if(!closed&&stamp===chatEpoch)preview.append(E("p",err.message));}});preview.append(confirm);}
    history.append(preview);return;
   }
   const submit = () => opts.chat(device?.id ?? null, point, question, exchanges.slice(-2), responseLanguage.slice(0, 2),voiceTurn);
   result = await submit();
   const deadline = Date.now() + (voiceTurn?50000:260000);
   let draft=null;
   while (["starting","pending","busy"].includes(result.llm_status) && Date.now() < deadline) {
    busyNote.textContent = result.llm_status === "starting" ? "Démarrage du moteur serveur…" : result.llm_status === "busy" ? "Moteur occupé, nouvelle tentative…" : "RoboCare AI rédige…";
    await new Promise(resolve => setTimeout(resolve, result.llm_status==="busy"?2500:voiceTurn?500:1400));
    if (closed || stamp !== chatEpoch) return;
    result = result.llm_status === "pending" ? await opts.poll(result.job_id) : await submit();
    if(result.llm_status==="pending"&&typeof result.partial_text==="string"&&result.partial_text){if(!draft){draft=E("p","","assistant-answer assistant-preview");history.append(draft);}draft.textContent=result.partial_text;previewVoice(result.partial_text);history.scrollTop=history.scrollHeight;busyNote.textContent=responseLanguage.startsWith("en")?"Continuing the answer…":"Suite de la réponse en cours…";}
   }
   if (closed || stamp !== chatEpoch) return;
   if (["generated","tool_result"].includes(result.llm_status)) {
    const source = A(E("details", null, "assistant-source"), E("summary", "À propos de la réponse"),
     E("p", result.llm_model + (result.llm_status==="tool_result"?" · calcul serveur à partir des données autorisées.":" · génération à vérifier.")+" Aucune modification exécutée."));
    for(const doc of result.sources||[]){if(typeof doc.document==="string"&&typeof doc.section==="string")source.append(E("p",doc.document+" · "+doc.section));}
    if(draft){draft.textContent=result.text;draft.classList.remove("assistant-preview");}else history.append(E("p",result.text,"assistant-answer"));history.append(source);
    if(Array.isArray(result.agent_plan)&&result.agent_plan.length){
      const plan=E("div",null,"assistant-results");
      plan.append(E("strong",responseLanguage.startsWith("en")?"Review plan":"Plan de travail à vérifier"));
      for(const row of result.agent_plan){const entry=E("div");entry.append(E("p",row.label+" · "+row.detail));if(opts.act)entry.append(B(responseLanguage.startsWith("en")?"Open workspace":"Ouvrir l’espace",()=>{toggle(false);opts.act(row.destination);}));plan.append(entry);}
      history.append(plan);
    }
    if(result.feedback_receipt&&opts.feedback){
     const group=E("div",null,"assistant-feedback"),notice=E("span","Votre avis sur cette réponse ?");
     const buttons=["helpful","unhelpful"].map((rating,i)=>B(i?"👎 À améliorer":"👍 Utile",async()=>{
      buttons.forEach(b=>b.disabled=true);
      try{await opts.feedback(result.feedback_receipt,rating);if(!closed&&stamp===chatEpoch){notice.textContent="Avis enregistré pour évaluation. Aucun entraînement automatique.";if(rating==="unhelpful"){history.append(E("p","Précisez ce qui doit être corrigé : RoboCare AI pourra tenir compte de votre précision dans cet échange."));input.focus();}}}
      catch{if(!closed&&stamp===chatEpoch){notice.textContent="Avis non enregistré. Réessayez.";buttons.forEach(b=>b.disabled=false);}}
     }));group.append(notice,...buttons);history.append(group);
    }
    const spokenPlan=Array.isArray(result.agent_plan)?result.agent_plan.map((step,i)=>(i+1)+". "+step.label+" : "+step.detail).join("\n"):"";
    if(result.answer_complete===false){
     const note=E("p",responseLanguage.startsWith("en")?"The demo engine reached a resource limit; the answer is not complete.":"Le moteur de démonstration a atteint sa limite de ressources ; la réponse est incomplète.");
     const more=B(responseLanguage.startsWith("en")?"Continue":"Continuer",()=>{if(!pending){stopSpeech();ask(responseLanguage.startsWith("en")?"Continue the previous answer from where you stopped.":"Continue la réponse précédente là où tu t’es arrêté, sans te répéter.");}});more.classList.add("assistant-continue");history.append(note,more);
    }
    lastReply = {text: [result.text,spokenPlan].filter(Boolean).join("\n"), language: responseLanguage};
    modelMode.textContent = result.llm_model;
    exchanges.push({question, reply: result.text});
    if (exchanges.length > 2) exchanges.shift();
    finishVoice(lastReply);
   } else {
    const text = result.llm_status === "busy" ? "Une génération est déjà en cours. Tu peux renvoyer ton message dans quelques instants." :
     result.llm_status === "timeout" ? (responseLanguage.startsWith("en")?"The model exceeded its generation time limit. Your question is retained; try a shorter question or a workspace shortcut.":"Le moteur IA a dépassé son délai de calcul. Votre question est conservée ; essayez une question plus courte ou un raccourci métier.") :
     result.llm_status === "starting" || result.llm_status === "pending" ? "Le délai de réponse a été dépassé." :
     "Le moteur de conversation est indisponible sur ce service pour le moment.";
    if(draft){draft.classList.remove("assistant-preview");history.append(E("p",responseLanguage.startsWith("en")?"Partial answer retained.":"Réponse partielle conservée."));lastReply={text:draft.textContent,language:responseLanguage};}history.append(E("p", text));
    input.value = question;stopLive();
   }
   const actionLabels = {open_inventory:"Ouvrir le stock",open_cases:"Ouvrir les dossiers",open_fleet:"Ouvrir le parc",open_dashboard:"Ouvrir le tableau de bord",open_messages:"Ouvrir la messagerie",draft_incident:"Ouvrir un brouillon"};
   if (opts.act && Object.hasOwn(actionLabels, result.workspace_action)) {
    history.append(B(actionLabels[result.workspace_action], () => {
     toggle(false);
     opts.act(result.workspace_action);
    }));
   }
   // The visible transcript belongs to this session until explicitly cleared.
   // Only the context sent to the model is bounded; do not delete displayed answers.
   history.scrollTop = history.scrollHeight;
  } catch {
   if (!closed && stamp === chatEpoch) stopLive();
   if (!closed && stamp === chatEpoch) {history.append(E("p", "Réponse indisponible. Votre message est conservé ; réessayez."));input.value=question;}
  } finally {
   pending = false;
   send.disabled = false;
   if(resumeInterruptedTurn&&live&&!closed&&stamp===chatEpoch){resumeInterruptedTurn=false;resumeAfterSpeech(voiceEpoch);}
   if (!closed && stamp === chatEpoch){busyNote.textContent="";turnLatency.textContent="Dernier tour : "+((performance.now()-sentAt)/1000).toFixed(2).replace(".",",")+" s (envoi → résultat à l’écran).";}
  }
 }
 const heading = E("h3", "RoboCare AI");
 heading.id = "assistant-title";
 chat.setAttribute("aria-labelledby", heading.id);
 const header = A(E("div", null, "assistant-header"), heading, modelMode);
 const reset = B("Effacer la conversation", resetConversation);
 const search=B("Rechercher",()=>{stopLive();input.value="rechercher : ";input.focus();});
 const tools=A(E("div",null,"assistant-prompts"),search,B("Mes dossiers",()=>ask("Ouvre mes dossiers")),B("Mes indicateurs",()=>ask("Mes indicateurs")),B("Visite guidée",()=>ask("Présente-moi l’application")));
 if(opts.publicResearch)tools.append(B("Recherche publique",()=>{stopLive();input.value="Recherche sur internet : ";input.focus();}));
 if(opts.draftIncident)tools.append(B("Préparer un signalement",()=>{stopLive();input.value="Préparer un signalement : ";input.focus();}));
 for(const [action,label] of [["open_fleet","Parc"],["open_planning","Planning"],["open_inventory","Stock"],["open_messages","Messages"],["open_monitor","Supervision"]])if(opts.canAct?.(action))tools.append(B(label,()=>{stopLive();if(opts.act(action))toggle(false);}));
 reset.className = "assistant-reset";
 const studyPanel=A(E("details",null,"assistant-study-panel"),E("summary","Évaluation volontaire de RoboCare AI"));
 const studyBody=E("div",null,"assistant-study");studyPanel.append(studyBody);
 function displayStudy(data){
  if(closed)return;
  studyBody.replaceChildren(E("p","Scénarios fictifs, réponses préparées. Aucun texte de conversation enregistré. Candidat hors ligne calculé automatiquement lorsque les votes requis sont disponibles ; aucun modèle déployé modifié."));
  const todo=data.cases.find(c=>!c.vote);
  studyBody.append(E("p",data.cases.filter(c=>c.vote).length+" / "+data.cases.length+" évaluations enregistrées","assistant-study-progress"));
  if(todo){
   studyBody.append(E("strong",todo.question),E("p","A · "+todo.A),E("p","B · "+todo.B));
   const actions=A(E("div",null,"assistant-prompts"));
   for(const [choice,label] of [["A","Préférer A"],["B","Préférer B"],["tie","Équivalentes"]]){
    actions.append(B(label,async()=>{for(const b of actions.querySelectorAll("button"))b.disabled=true;try{displayStudy(await opts.vote(todo.id,choice));}catch{await loadStudy();}}));
   }studyBody.append(actions);
  }
  if(opts.exportStudy)studyBody.append(B(rcsTranslate("Exporter les votes anonymisés"),async()=>{try{const data=await opts.exportStudy();if(closed)return;const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));const a=E("a");a.href=url;a.download="robocare-preferences.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}catch{if(!closed)studyBody.append(E("p","Export indisponible."));}}));
 }
 async function loadRewardProgress(){
  if(!opts.rewardReadiness||closed)return;
  try{
   const data=await opts.rewardReadiness();if(closed)return;
   const panel=E("div",null,"assistant-results");
   panel.append(E("strong",rcsTranslate("Apprentissage de préférences · hors ligne")),E("p",data.reviewer_accounts+" comptes évaluateurs · "+data.total_votes+" votes enregistrés · "+data.ready_cases+"/"+data.total_cases+" cas prêts."));
   panel.append(E("p","Minimum : trois comptes et trois votes décisifs par cas. L’indépendance des évaluateurs doit être vérifiée séparément."));
   const button=B(rcsTranslate("Entraîner le prototype de récompense"),async()=>{if(!window.confirm("Lancer uniquement l’apprentissage hors ligne, sans modifier les modèles déployés ?"))return;button.disabled=true;try{const r=await opts.fitReward();if(!closed)panel.append(E("p","Loss entraînement : "+r.result.train_loss_before.toFixed(4)+" → "+r.result.train_loss_after.toFixed(4)+" · loss test : "+r.result.test_log_loss.toFixed(4)+". Aucun poids LLM modifié."));}catch{if(!closed)panel.append(E("p","Entraînement refusé ou données insuffisantes."));}finally{button.disabled=false;}});
   if(data.offline_candidate){const r=data.offline_candidate;panel.append(E("p","Candidat hors ligne calculé · loss test : "+r.test_log_loss.toFixed(4)+" · publication non autorisée."));}
   button.disabled=!data.ready_for_offline_fit;panel.append(button);studyBody.append(panel);
  }catch{if(!closed)studyBody.append(E("p","Bilan des votes indisponible."));}
 }
 async function loadStudy(){try{displayStudy(await opts.study());await loadRewardProgress();}catch{if(!closed)studyBody.replaceChildren(E("p","Évaluation réservée aux comptes initiaux autorisés."));}}
 studyPanel.addEventListener("toggle",()=>{if(studyPanel.open&&opts.study)loadStudy();});
 if(!opts.study)studyPanel.hidden=true;
 history.append(welcome());
 // Layout: header, context, conversation, suggestions, then one composer with every
 // input mode in a single toolbar. Rare settings stay in the voice settings panel.
 const closeChat=B(rcsTranslate("Fermer"), () => toggle(false));closeChat.classList.add("assistant-close");
 voiceSettings.querySelector("div")?.append(micCheck);
 const composerTools=A(E("div",null,"assistant-composer-tools"),attachmentButton,cameraButton,record,voice,finishTurn,listen,interrupt);
 composer.append(composerTools);
 const footer=A(E("div",null,"assistant-footer"),voiceSettings,studyPanel,reset);
 chat.append(A(E("div",null,"assistant-topbar"),header,closeChat), scope, history, tools, attachmentInput, attachmentNotice, attachmentTray, cameraPanel, composer, voiceNotice, micResult, busyNote, turnLatency, audioLatency, liaMetrics, footer, voiceControls);

 document.body.append(chat, chatToggle);
 return {
  open() { toggle(true); },
  setPreferences(lang,speed,turn){if(["fr-FR","en-US"].includes(lang)&&lang!==language.value){stopSpeech();language.value=lang;loadVoices();}if(Number.isFinite(speed))rate.value=String(Math.min(1.35,Math.max(.85,speed)));if(["manual","1200","2000","3500"].includes(turn)&&turnPause.value!==turn){clearTimeout(turnTimer);turnPause.value=turn;if(recording&&live)scheduleTurn(voiceEpoch);}},
  setEquipment(device) {
   current = device;
   scope.textContent = device ? device.family + " · " + device.id + " · rejeu" : "Assistance à votre espace de travail";
  },
  dispose() {
   closed = true;
   chatEpoch++;
   stopSpeech();
   window.speechSynthesis?.removeEventListener?.("voiceschanged",loadVoices);
   if(ocrWorker){const pending=ocrWorker;ocrWorker=null;pending.then(w=>w.terminate()).catch(()=>{});}
   clearAttachments();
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
 const time = E("p", "Mesures de latence au premier flux reçu.");
 time.id = "equipment-monitor-time";
 const next = B("Point suivant", tick);
 let paused=false;const pause=B("Pause",()=>{paused=!paused;pause.textContent=paused?"Reprendre":"Pause";pause.setAttribute("aria-pressed",String(paused));});pause.setAttribute("aria-pressed","false");
 function tick() {
  if (!root.isConnected) { dispose(); return; }
  if (busy || document.visibilityState === "hidden" || root.classList.contains("page-inactive") || root.hidden) return;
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
 const sheet = E("section", null, "equipment-sheet"); sheet.id = "equipment-sheet";
 sheet.setAttribute("aria-labelledby", "equipment-sheet-title");
 const windowPicker = E("select"); windowPicker.id = "equipment-window";
 for (const [value,text] of [["8","Tous les points rejoués"],["4","4 derniers points"],["2","2 derniers points"]]) {
  const option = E("option", rcsTranslate(text)); option.dataset.fr = text; option.value = value; windowPicker.append(option);
 }
 windowPicker.addEventListener("change", () => load());
 const flowGrid = A(E("div", null, "equipment-console"), mediaRoot, stage, audioScope);
 const research=E("section",null,"equipment-research"),researchBody=E("div"),researchStatus=E("p","Choisir une machine et consulter la source publique.","muted");
 let researchRequest=0;
 const researchButton=B("Consulter les signalements FDA",async()=>{
  const id=selected,req=++researchRequest;
  researchButton.disabled=true;researchStatus.textContent="Consultation de la source publique…";researchBody.replaceChildren();
  try{
   const data=await opts.vigilance(id);
   if(closed||req!==researchRequest||id!==selected)return;
   researchStatus.textContent=data.status==="available"?"Source FDA · recherche : "+data.query+" · "+new Date(data.checked_utc).toLocaleString("fr-FR"):data.status==="no_results"?"Aucun résultat pour ce mot-clé FDA.":"Source temporairement indisponible.";
   const rows=E("div",null,"vigilance-counts");
   const translations={"Malfunction":"Dysfonctionnements","Injury":"Blessures signalées","Death":"Décès signalés","Other":"Autres événements","No answer provided":"Non renseigné"};
   for(const row of data.counts||[]){rows.append(A(E("article"),E("span",translations[row.label]||row.label),E("strong",row.count.toLocaleString("fr-FR"))));}
   const link=E("a","Source et méthode");link.href="https://open.fda.gov/apis/device/event/";link.target="_blank";link.rel="noopener noreferrer";
   researchBody.append(rows,A(E("details"),E("summary","ⓘ Périmètre et limites"),E("p",data.limitation),link));
  }catch{if(req===researchRequest)researchStatus.textContent="Source temporairement indisponible.";}
  finally{if(req===researchRequest)researchButton.disabled=false;}
 });
 research.append(E("h3",rcsTranslate("Veille biomédicale")),E("p","Signalements réels · source publique FDA · hors parc local","muted"),researchButton,researchStatus,researchBody);
 research.hidden=!opts.vigilance;
 const sourceNote = E("p", "Rejeu automatique · simulation", "muted");
 const toolbar = A(E("div", null, "replay-controls"), picker, pause, next);
 const health = A(E("div", null, "equipment-health"), status, time);
 const alerts = replayAlerts();
 // UX-03: the fleet is a visible, filterable and sortable table (priority first);
 // each row opens the equipment sheet below. Replay data only, never live sensors.
 const tr=rcsTranslate;
 // Static labels are re-translated on every render so a locale switch applies.
 const localized=[];const LT=(node,fr)=>{localized.push([node,fr]);node.textContent=tr(fr);return node;};
 const relocalize=()=>{for(const [node,fr] of localized)node.textContent=tr(fr);};
 const priorityRank = {red:0, orange:1, gray:2, green:3};
 const shortState = {green:"Normal",orange:"Vigilance",red:"Critique",gray:"Sans données"};
 const fleetSummary = E("div", null, "fleet-summary");
 const fleetOverview = E("div",null,"fleet-overview");
 const filterState = E("select"), filterService = E("select"), filterText = E("input");
 filterState.id = "fleet-filter-state"; filterService.id = "fleet-filter-service"; filterText.id = "fleet-filter-text";
 filterText.type = "search"; filterText.maxLength = 40; filterText.autocomplete = "off";
 for (const [value,label] of [["all","Tous les états"],["attention","À traiter (critique, vigilance, sans données)"],["red","Critique"],["orange","Vigilance"],["gray","Sans données"],["green","Normal"]]) {
  const option = LT(E("option"), label); option.value = value; filterState.append(option);
 }
 const label = (text, control) => { const l = LT(E("label"), text); l.htmlFor = control.id; return A(E("div", null, "fleet-filter"), l, control); };
 const filters = A(E("div", null, "fleet-filters"), label("État", filterState), label("Service", filterService), label("Rechercher un équipement", filterText));
 const fleetCount = E("p", "", "muted"); fleetCount.setAttribute("role","status"); fleetCount.id = "fleet-count";
 const table = E("table", null, "fleet-table"), tbody = E("tbody");
 const caption = LT(E("caption"), "Parc du périmètre — état au dernier point rejoué, priorités en premier");
 const head = E("tr");
 for (const h of ["Équipement","Service","Criticité","État","Indice","Point"]) { const th = LT(E("th"), h); th.scope = "col"; head.append(th); }
 table.append(caption, A(E("thead"), head), tbody);
 const fleet = A(E("div", null, "equipment-fleet"), table);
 const fleetPanel = A(E("details", null, "fleet-panel"), LT(E("summary"), "Parc du périmètre · tableau filtrable"), filters, fleetCount, fleetSummary, fleet);
 fleetPanel.open = true;
 let lastDevices = [];
 for (const control of [filterState, filterService]) control.addEventListener("change", () => updateFleet(lastDevices));
 filterText.addEventListener("input", () => updateFleet(lastDevices));
 function matches(device) {
  const state = filterState.value, service = filterService.value, text = filterText.value.trim().toLowerCase();
  if (state === "attention" ? device.status === "green" : state !== "all" && device.status !== state) return false;
  if (service && device.service !== service) return false;
  return !text || (device.family + " " + device.id + " " + device.service).toLowerCase().includes(text);
 }
 function updateFleet(devices) {
  lastDevices = devices; relocalize();
  for (const option of windowPicker.options) option.textContent = tr(option.dataset.fr);
  const services = [...new Set(devices.map(d => d.service))].sort();
  if (filterService.options.length !== services.length + 1) {
   const keep = filterService.value;
   filterService.replaceChildren(Object.assign(E("option", "Tous les services"), {value:""}), ...services.map(v => Object.assign(E("option", v), {value:v})));
   filterService.value = services.includes(keep) ? keep : "";
  }
  filterService.options[0].textContent = tr("Tous les services");
  const rows = devices.filter(matches).sort((a,b) => priorityRank[a.status]-priorityRank[b.status] || a.id.localeCompare(b.id));
  tbody.replaceChildren(...rows.map(device => {
   const last = device.events.at(-1);
   const open = B(device.family + " · " + device.id, () => { selected = device.id; picker.value = selected; load(); });
   open.classList.add("fleet-device"); open.dataset.health = device.status;
   open.setAttribute("aria-pressed", String(selected === device.id));
   open.setAttribute("aria-label", tr("Ouvrir la fiche") + " " + device.family + " " + device.id);
   const badge = E("span", tr(shortState[device.status]), "fleet-state"); badge.dataset.health = device.status;
   const row = A(E("tr"), A(E("th"), open), E("td", device.service),
    E("td", tr(device.project_priority ? "Vital · prioritaire" : "Standard")), A(E("td"), badge),
    E("td", device.value == null ? "—" : String(device.value)), E("td", (last.sequence + 1) + " / 8"));
   row.querySelector("th").scope = "row";
   if (selected === device.id) row.setAttribute("aria-current", "true");
   row.dataset.health = device.status;
   return row;
  }));
  if (!rows.length) tbody.append(A(E("tr"), Object.assign(E("td", tr("Aucun équipement ne correspond aux filtres.")), {colSpan:6})));
  fleetCount.textContent = rows.length + " / " + devices.length + " " + tr("équipements affichés");
 }
 picker.addEventListener("change", () => { selected = picker.value; load(); });
 root.replaceChildren(A(E("div", null, "equipment-page-heading"),
  E("h2", "Supervision des équipements"), sourceNote), toolbar, health, fleetOverview, fleetPanel, sheet, flowGrid, alerts.view, journal, research);
 load();
 if (!opts.static) timer = setInterval(()=>{if(!paused)tick();}, 3000);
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

 function renderSheet(device, last) {
  const tr = rcsTranslate;
  const title = E("h3", tr("Fiche équipement") + " · " + device.family + " · " + device.id); title.id = "equipment-sheet-title"; queueMicrotask(()=>document.dispatchEvent(new CustomEvent("rcs:detail",{detail:{label:tr("Fiche équipement")+" "+device.id,node:title}})));
  const facts = E("dl", null, "equipment-facts");
  const state = E("span", labels[device.status], "fleet-state"); state.dataset.health = device.status;
  for (const [k, v] of [["Identifiant", device.id], ["Famille", device.family], ["Service", device.service],
                        ["Criticité", tr(device.project_priority ? "Vital · prioritaire" : "Standard")], ["État au dernier point", state],
                        ["Dernier point", (last.sequence + 1) + " / 8 · " + (last.received_utc ? new Date(last.received_utc).toISOString().slice(11,19) + " UTC" : tr("signal absent"))],
                        ["Source", tr("Rejeu synthétique · aucun capteur réel raccordé")]]) {
   facts.append(A(E("div"), E("dt", tr(k)), typeof v === "string" ? E("dd", v) : A(E("dd"), v)));
  }
  // Anomaly history: every state change across the replayed points.
  const changes = [];
  device.events.forEach((e, i) => { if (i && e.status !== device.events[i-1].status) changes.push([device.events[i-1], e]); });
  const history = E("ol", null, "anomaly-history");
  for (const [before, after] of changes.reverse()) {
   const tag = E("span", shortStateLabel(after.status), "fleet-state"); tag.dataset.health = after.status;
   history.append(A(E("li"), E("strong", tr("Point") + " " + (after.sequence + 1)), " · " + new Date(after.event_utc).toISOString().slice(11,19) + " UTC · " + shortStateLabel(before.status) + " → ", tag));
  }
  const historyBlock = A(E("div", null, "anomaly-block"), E("h4", tr("Historique des anomalies · rejeu")),
   changes.length ? history : E("p", tr("Aucun changement d’état sur les points rejoués."), "muted"));
  const windowRow = A(E("div", null, "fleet-filter"), Object.assign(E("label", tr("Fenêtre des graphiques")), {htmlFor:"equipment-window"}), windowPicker);
  sheet.replaceChildren(title, facts, historyBlock, windowRow);
 }
 function shortStateLabel(state){return rcsTranslate({green:"Normal",orange:"Vigilance",red:"Critique",gray:"Sans données"}[state]);}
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
  updateFleet(snapshot.devices);
  const device = snapshot.devices.find(item => item.id === selected);
  const last = device.events[device.events.length - 1];
  opts.onDevice?.(device);
  status.textContent = labels[device.status] + " · " + device.family;
  status.dataset.health = device.status;
  const transport = opts.static ? "temps de calcul local" : "aller-retour HTTP mesuré";
  time.textContent = transport + " : " + rtt.toFixed(1) + " ms · capteur réel non raccordé";
  const tags = A(E("div", null, "instrument-heading"), E("h3", "Signal séquentiel"),
   E("span", "Point " + (last.sequence + 1) + " / 8", "muted"));
  const value = E("strong", last.value == null ? "Signal absent" : last.value + " / 100", "trace-value");
  renderSheet(device, last);
  const shown = device.events.slice(-Number(windowPicker.value || 8));
  const chart = graph(shown);
  chart.setAttribute("aria-label", "Indice synthétique du rejeu " + device.id);
  trace.replaceChildren(A(E("div",null,"trace-chart-card"),E("h4","Indice simulé · 0 à 100"),value,chart),A(E("div",null,"trace-chart-card"),E("h4","Délai de réception simulé (ms)"),E("strong",last.simulated_latency_ms==null?"Signal absent":last.simulated_latency_ms+" ms","trace-value"),graph(shown,"simulated_latency_ms")));
  const forecasts=device.forecast||[];
  const projection=forecasts.find(f=>f.horizon_points===2);
  const slope=projection?.slope_per_point??null;
  const estimate=projection?.index??null;
  const futureState={green:"Normal",orange:"Vigilance",red:"Critique",gray:"Indéterminé"};
  const future=E("div",null,"forecast-cards");
  for(const f of forecasts){const card=A(E("article"),E("span","Projection +"+f.horizon_points+" point(s)"),E("strong",f.index===null?"Signal insuffisant":f.index+" / 100"),E("span",futureState[f.state]||"Indéterminé"));card.dataset.forecastState=f.state;future.append(card);}
  const planning=E("div",null,"maintenance-planning");
  const plan=[
   ["Préventif",device.status==="green"?"Suivi courant":"Revue à planifier"],
   ["Prédiction",estimate===null?"Signal insuffisant":estimate+" / 100","Projection linéaire de deux points du rejeu, pas une probabilité de panne."],
   ["Prévision",slope===null?"Non calculable":(slope>=0?"+":"")+slope.toFixed(1)+" / point","Tendance récente de l’indice fictif."],
   ["Correctif",device.status==="red"?"Revue prioritaire":device.status==="gray"?"Signal à vérifier":"Surveillance"],
   ["Recommandation",device.status==="red"?"Transmettre au biomédical":device.status==="orange"?"Planifier une revue":device.status==="gray"?"Vérifier la disponibilité des données":"Continuer le suivi"]
  ];
  for(const [name,value,note] of plan){const card=A(E("article"),E("span",name),E("strong",value));if(note)card.append(A(E("details"),E("summary","ⓘ Méthode"),E("p",note)));planning.append(card);}
  stage.replaceChildren(tags, trace, E("h3","Maintenance · aide à la décision simulée"),E("p",device.project_priority?"Équipement sensible du projet : revue humaine prioritaire et plan de continuité à confirmer.":"Équipement du parc : revue planifiée selon le contexte et les droits.","muted"),planning,E("h4","Risque futur · projection du rejeu uniquement"),future,A(E("details",null,"chart-info"),E("summary","ⓘ Événement et périmètre"),E("p","Dernier événement simulé · "+last.log),E("p","Aucun diagnostic ou réglage automatique. Prévision de panne réelle non validée.")));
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
    const cell = E("td", timestamp ? null : "Heure non enregistrée");
    if (timestamp) {
     const utc = new Date(timestamp).toISOString();
     const timeLabel = E("time", utc.slice(11, 23));
     timeLabel.dateTime = utc;
     timeLabel.title = utc;
     cell.append(timeLabel);
    }
    item.append(cell);
   }
   for (const value of [row.simulated_latency_ms ?? "Non mesuré", row.value ?? "Non mesuré", labels[row.status] + " · " + row.log])
    item.append(E("td", String(value)));
   body.append(item);
  }
  timeline.replaceChildren(A(E("div", null, "tablewrap"), A(E("table"), A(E("thead"), header), body)));
  if (lastMedia !== selected) {
   researchRequest++;researchButton.disabled=false;researchBody.replaceChildren();researchStatus.textContent="Consulter les signalements de cette famille d’équipement.";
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
   if (!closed && request === epoch) {show(snapshot, performance.now() - started);root.dataset.lastSnapshot=new Date().toLocaleString("fr-FR");}
  } catch(error) {
   if (!closed) {
    if(root.dataset.lastSnapshot&&![401,403].includes(error.status)){
     alerts.reset();opts.onDevice?.(null);status.textContent="Gris — actualisation interrompue ; dernière vue conservée.";status.dataset.health="gray";time.textContent="Dernier flux vérifié : "+root.dataset.lastSnapshot+" · données non actualisées";return;
    }
    delete root.dataset.lastSnapshot;
    clearMedia();
    opts.onDevice?.(null);
    alerts.reset();
    updateFleet([]);
    fleetSummary.replaceChildren();
    fleetOverview.replaceChildren(fleetDistribution([]));
    status.textContent = "Gris — flux inaccessible";
    status.dataset.health = "gray";
    time.textContent = "Aucun nouveau flux mesuré.";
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
