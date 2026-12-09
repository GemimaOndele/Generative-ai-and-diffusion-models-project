function audibleWav(bytes,amplified){
 const copy=bytes.slice();
 if(!amplified)return copy;
 const v=new DataView(copy.buffer,copy.byteOffset,copy.byteLength);
 if(copy.length!==320044||v.getUint32(0)!==0x52494646||v.getUint32(36)!==0x64617461||v.getUint32(40,true)!==320000)throw Error("WAV non conforme");
 // Same fixed gain for both recordings, bounded by full scale. Original bytes and scientific statistics untouched.
 for(let i=44;i<copy.length;i+=2){v.setInt16(i,Math.max(-32768,Math.min(32767,20*v.getInt16(i,true))),true)}
 return copy;
}
function audiblePlayer(player,bytes,urls){
 const label=document.createElement("label"),select=document.createElement("select");
 label.textContent="Niveau d’écoute : ";select.setAttribute("aria-label","Niveau d’écoute");
 for(const [value,title] of [["boost","Amplifié ×20 (+26,0 dB)"],["original","Original (niveau source)"]]){const opt=document.createElement("option");opt.value=value;opt.textContent=title;select.append(opt)}
 let url;
 function setSource(){player.pause();if(url){URL.revokeObjectURL(url);const i=urls.indexOf(url);if(i>=0)urls.splice(i,1)}url=URL.createObjectURL(new Blob([audibleWav(bytes,select.value==="boost")],{type:"audio/wav"}));urls.push(url);player.src=url;player.volume=0.60;}
 select.addEventListener("change",setSource);setSource();label.append(select);return label;
}
const biomedicalVideos=[
 {"id":"US-PHANTOM-01","title":"Échographie — fantôme de test","brand":"Appareil du parc : non identifié","source":"James R. McLaughlan, Lewis Howell, Nicola Ingram · CC BY 4.0","url":"https://commons.wikimedia.org/wiki/File:Imaging_video_taken_on_a_COVID-19_lung_ultrasound_phantom.webm","embed":"/media/US-PHANTOM-01.webm","description":"3,066 s · vidéo documentaire réelle du fantôme, sans patient ni piste audio. Transcodage VP9 à 640 px, métadonnées retirées ; pas de diagnostic ni de mesure du parc.","kind":"native"},
 {id:"MRI-AV-01",title:"IRM — sons dans la salle d’examen",brand:"GE Signa Excite HDxt (référence associée ; modèle de chaque séquence à confirmer)",source:"MRIPETCTSOURCE / Medical Imaging Source",url:"https://www.youtube.com/watch?v=tHdIv0sUJRI",embed:"https://www.youtube-nocookie.com/embed/tHdIv0sUJRI",description:"Enregistrement en salle d’IRM et analyse fréquentielle. Vidéo documentaire ; pas une mesure de notre parc.",kind:"embed"},
 {id:"PUMP-AV-01",title:"Pompe à perfusion — alarme Infusomat Space",brand:"B. Braun · Infusomat Space",source:"B. Braun Colombia",url:"https://www.youtube.com/watch?v=tXhrgg35F_4",embed:"https://www.youtube-nocookie.com/embed/tXhrgg35F_4",description:"Présentation d’une alarme par le fabricant. Bande-son originale, commentaire éventuel ; pas un dataset de panne.",kind:"embed"},
 {id:"CT-VID-01",title:"Scanner CT — rotation du portique",brand:"Fabricant et modèle : ND",source:"Hellerhoff avec R. Markwitz · CC BY-SA 3.0",url:"https://commons.wikimedia.org/wiki/File:CT-Rotation.ogv",embed:"/media/CT-VID-01.webm",description:"90,44 s · vidéo locale, sans piste audio à la source. Transcodage VP9, licence conservée ; pas un enregistrement de bruit.",kind:"native"},
 {id:"MRI-PHANTOM-01",title:"IRM — dispositif mécanique de test (fantôme)",brand:"Fabricant et modèle : ND",source:"Biomedizinische NMR Forschungs GmbH · CC BY-SA 3.0",url:"https://commons.wikimedia.org/wiki/File:Motion_Phantom_in_Head_Coil_of_MR_Scanner.ogv",embed:"/media/MRI-PHANTOM-01.webm",description:"10 s · dispositif de test placé dans une antenne de tête hors scanner. Vidéo et son natif synchronisés, transcodage VP9/Opus ; bruit exclusif non certifié.",kind:"native"}
];
function buildVideoLibrary(root){
 root.replaceChildren();
 for(const entry of biomedicalVideos){
  if(entry.kind==="embed")continue; // Narration/content not independently verified.
  const card=document.createElement("article"),h=document.createElement("h3"),meta=document.createElement("p"),description=document.createElement("p"),button=document.createElement("button"),stage=document.createElement("div"),ref=document.createElement("a");
  card.className="biomedical-video-card";h.textContent=entry.title;meta.textContent=entry.brand+" · "+entry.source;description.textContent=entry.description;button.type="button";button.textContent="Lire dans RoboCare";button.dataset.videoId=entry.id;stage.className="biomedical-video-stage";ref.href=entry.url;ref.target="_blank";ref.rel="noopener noreferrer";ref.textContent="Source / attribution";
  if(entry.kind==="native"){
   const player=document.createElement("video"),status=document.createElement("p"),retry=document.createElement("button");
   player.controls=true;player.preload="metadata";player.playsInline=true;player.dataset.videoId=entry.id;player.setAttribute("aria-label",entry.title);player.volume=0.5;
   status.className="media-status";status.setAttribute("role","status");status.textContent="Chargement de la vidéo…";
   retry.type="button";retry.textContent="Recharger la vidéo";retry.hidden=true;
   const load=()=>{status.textContent="Chargement de la vidéo…";retry.hidden=true;player.src=entry.embed;player.load();};
   player.addEventListener("loadedmetadata",()=>{status.textContent="Vidéo prête · "+Math.ceil(player.duration)+" s";retry.hidden=true;});
   player.addEventListener("error",()=>{status.textContent="Vidéo indisponible. Vérifiez votre session et réessayez.";retry.hidden=false;});
   retry.addEventListener("click",load);stage.append(player,status,retry);button.hidden=true;load();
  }
  button.addEventListener("click",()=>{
   if(stage.childElementCount){stage.replaceChildren();button.textContent="Lire dans RoboCare";return;}
   // Explicit user action only; no external media loaded during ordinary navigation.
   if(entry.kind==="embed"){const frame=document.createElement("iframe");frame.title=entry.title;frame.src=entry.embed+"?rel=0";frame.allow="encrypted-media; picture-in-picture; fullscreen";frame.allowFullscreen=true;frame.referrerPolicy="strict-origin-when-cross-origin";stage.append(frame);}
   else{const player=document.createElement("video");player.controls=true;player.preload="metadata";player.playsInline=true;player.src=entry.embed;stage.append(player);}
   button.textContent="Fermer le lecteur";
  });
  const info=document.createElement("details"),summary=document.createElement("summary");info.className="media-credits";summary.textContent="ⓘ Informations et droits";info.append(summary,meta,description,ref);
  if(entry.kind==="native"){const license=document.createElement("a");const by4=entry.id==="US-PHANTOM-01";license.href=by4?"https://creativecommons.org/licenses/by/4.0/":"https://creativecommons.org/licenses/by-sa/3.0/";license.target="_blank";license.rel="noopener noreferrer";license.textContent=by4?"Licence CC BY 4.0":"Licence CC BY-SA 3.0";info.append(document.createTextNode(" · "),license);}
  card.append(h,button,stage,info);
  root.append(card);
 }
}
