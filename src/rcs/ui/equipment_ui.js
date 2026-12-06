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
 for(const v of [0,25,50,75,100]){const y=152-v*1.35;draw("line",{x1:40,y1:y,x2:610,y2:y,stroke:"#dce7eb"});draw("text",{x:30,y:y+4,"text-anchor":"end","font-size":10,fill:"#526978"},String(v))}
 let prev=null;events.forEach((e,i)=>{const x=40+i*570/7;draw("text",{x,y:169,"text-anchor":"middle","font-size":10,fill:"#526978"},String(e.sequence));if(e.value==null){prev=null;return}const y=152-e.value*1.35;if(prev)draw("line",{x1:prev[0],y1:prev[1],x2:x,y2:y,stroke:"#086f70","stroke-width":3});draw("circle",{cx:x,cy:y,r:4,fill:"#086f70"});prev=[x,y]});return s;
}
function syntheticSound(index){const C=window.AudioContext||window.webkitAudioContext;if(!C)return;const ctx=new C();ctx.resume().then(()=>{const osc=ctx.createOscillator(),gain=ctx.createGain();osc.type="sine";osc.frequency.value=180+index*25;gain.gain.setValueAtTime(.055,ctx.currentTime);gain.gain.exponentialRampToValueAtTime(.001,ctx.currentTime+.65);osc.connect(gain).connect(ctx.destination);osc.start();osc.stop(ctx.currentTime+.7);osc.onended=()=>ctx.close()}).catch(()=>ctx.close())}
function media(root,d){
 root.replaceChildren(E("h3","Médias de la famille sélectionnée"),E("p","Aucun média n’est une mesure de cette machine fictive. Les fichiers documentaires et les données de test sont séparés.","muted"));
 const capture=E("div",null,"monitor-media-grid");
 if(d.documentary_photo){const p=d.documentary_photo,img=E("img");img.src=p.path;img.alt=p.title;img.loading="lazy";img.className="equipment-photo";const source=E("a","Source · "+p.author+" · "+p.license);source.href=p.source;source.target="_blank";source.rel="noopener noreferrer";const lic=E("a"," · Licence");lic.href=p.license_url||({"CC BY-SA 3.0":"https://creativecommons.org/licenses/by-sa/3.0/","CC BY-SA 4.0":"https://creativecommons.org/licenses/by-sa/4.0/"}[p.license]);lic.target="_blank";lic.rel="noopener noreferrer";capture.append(A(E("section",null,"card"),E("strong",p.title),img,E("p","Photographie réelle d’un exemple de la famille ; pas une image de SIM ni un flux clinique. Redimensionnée, métadonnées retirées."),A(E("p"),source,lic)))}else capture.append(A(E("section",null,"card"),E("strong","Photo documentaire : ND"),E("p","Aucune photographie validée pour cette famille.")));
 for(const m of d.documentary_media||[]){const video=E("video");video.dataset.monitorVideo=m.id;video.controls=true;video.preload="metadata";video.playsInline=true;video.src=m.path;video.volume=.5;const canvas=E("canvas");canvas.hidden=true;canvas.setAttribute("aria-label","Image documentaire extraite du média "+m.id);const status=E("p","Image réelle : extraire une image de la vidéo.","muted");const snap=B("Extraire une image réelle",()=>{if(video.readyState<2){status.textContent="Lancer la vidéo avant de capturer une image.";return}canvas.width=video.videoWidth;canvas.height=video.videoHeight;canvas.getContext("2d").drawImage(video,0,0);canvas.hidden=false;status.textContent="Image documentaire extraite du fichier "+m.id+" à "+video.currentTime.toFixed(2)+" s ; pas une image clinique."});const a=E("a","Source · "+m.license);a.href=m.source;a.target="_blank";a.rel="noopener noreferrer";capture.append(A(E("section",null,"card"),E("strong",m.id+" · "+m.nature),E("p","Marque / modèle : ND"),...(m.author?[E("p",m.author+" · "+m.license+" · transcodage documentaire")]:[]),video,snap,canvas,status,a))}
 if(!(d.documentary_media||[]).length)capture.append(A(E("section",null,"card"),E("strong","Vidéo documentaire : ND"),E("p","Aucune vidéo native validée pour ce périmètre et cette famille.")));
 capture.append(A(E("section",null,"card"),E("strong","Son synthétique de test"),E("p","Tonalité générée, non représentative d’un équipement médical. Le MIMII amplifié reste dans la bibliothèque industrielle."),B("Écouter le signal de test",()=>syntheticSound(Number(d.id.slice(-2))))));root.append(capture);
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
 let lastMedia=null,current=null,chatEpoch=0;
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

 function dispose(){chat.remove();chatToggle.remove();closed=true;epoch++;if(timer)clearInterval(timer);timer=null;mediaRoot.replaceChildren()}
 function show(r,rtt){
  if(!r.devices.length){stage.replaceChildren(E("p","Aucun accès au parc pour ce métier."));mediaRoot.replaceChildren();return}
  if(!r.devices.some(x=>x.id===selected))selected=r.devices[0].id;
  picker.replaceChildren(...r.devices.map(d=>{const o=E("option",d.id+" · "+d.family+" · "+d.service);o.value=d.id;return o}));picker.value=selected;
  const d=r.devices.find(x=>x.id===selected),last=d.events[d.events.length-1];if(current&&current.id!==d.id){chatEpoch++;history.replaceChildren()}current=d;
  status.textContent=labels[d.status]+" · "+d.family+" · télémétrie réelle : ND";
  time.textContent="Traitement "+(r.server_processing_ms??"ND")+" ms ("+(opts.static?"calcul navigateur":"serveur")+") · "+(opts.static?"temps de calcul local":"aller-retour HTTP mesuré")+" : "+rtt.toFixed(1)+" ms · latence capteur réelle : ND · fraîcheur réelle : ND";
  const table=E("table"),head=E("tr");for(const h of ["N°","Événement simulé UTC","Réception simulée UTC","Délai simulé ms","Indice","État / journal"])head.append(E("th",h));table.append(A(E("thead"),head));const body=E("tbody");
  for(const e of d.events){const tr=E("tr");for(const v of [e.sequence,e.event_utc,e.received_utc??"ND",e.simulated_latency_ms??"ND",e.value??"ND",labels[e.status]+" · "+e.log])tr.append(E("td",String(v)));body.append(tr)}table.append(body);
  const data=graph(d.events);data.setAttribute("aria-label","Capture synthétique du flux d’indice "+d.id);
  stage.replaceChildren(E("h3",d.id+" — "+d.family),E("p","Horodatage de consultation : "+r.snapshot_utc+" · scénario "+r.step+"/7","muted"),E("p","Capture synthétique du flux et journal technique — indice abstrait 0–100, jamais une valeur physique."),data,A(E("div",null,"tablewrap"),table));
  if(lastMedia!==selected){media(mediaRoot,d);lastMedia=selected;}
 }
 async function load(){if(closed||busy)return;busy=true;const e=++epoch,t=performance.now();try{const r=await fetchSnapshot(seq);if(closed||e!==epoch)return;show(r,performance.now()-t)}catch(err){if(!closed){current=null;chatEpoch++;history.replaceChildren();status.textContent="Gris — flux inaccessible";time.textContent="Latence et fraîcheur : ND";stage.replaceChildren();mediaRoot.replaceChildren();lastMedia=null;if(timer){clearInterval(timer);timer=null;play.textContent="Démarrer le rejeu"}}}finally{busy=false}}
 picker.addEventListener("change",()=>{selected=picker.value;load()});root.replaceChildren(E("h2","Monitoring détaillé par équipement"),E("p","Rejeu borné de 8 points. Les temps d’événement et de réception sont simulés ; la durée de traitement est mesurée. Aucun flux hospitalier.","muted"),A(E("div",null,"toolbar"),picker,play,next,refresh),status,time,A(E("div",null,"equipment-jumps"),B("Images, vidéos et sons",()=>mediaRoot.scrollIntoView({block:"start"})),B("Flux et journaux",()=>stage.scrollIntoView({block:"start"})),...((opts.ask||opts.assistant)?[B("Assistant IA — mode règles",()=>{chat.classList.remove("chat-collapsed");chatToggle.setAttribute("aria-expanded","true")})]:[])),mediaRoot,stage);if(opts.ask||opts.assistant)document.body.append(chat,chatToggle);load();return dispose;
}
})();
