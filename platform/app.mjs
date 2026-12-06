import {roles,modules,canView,devices,statusLabels,equipmentAt,distribution,initialState,nextAction,advance,actionLabels,stateLabels,questions,reply,docs} from "./core.mjs";
import {equipmentScene} from "./equipment3d.mjs";
import {mimiiSamples} from "./mimii_samples.mjs";
import {importEvidence,sourceCatalog,roleDescriptions,logEvidence} from "./catalog.mjs";
const $=id=>document.getElementById(id);
const el=(tag,txt,cls)=>{const n=document.createElement(tag);if(txt!==undefined&&txt!==null)n.textContent=txt;if(cls)n.className=cls;return n};
const add=(root,...children)=>{root.append(...children);return root};
const btn=(label,fn,cls)=>{const b=el("button",label,cls);b.type="button";b.addEventListener("click",fn);return b};
const card=(title,...nodes)=>add(el("section",null,"card"),el("h2",title),...nodes);
const grid=(...nodes)=>add(el("div",null,"grid"),...nodes);
const metric=(label,value,detail)=>add(el("section",null,"card"),el("div",label,"caption"),el("strong",String(value),"metric"),el("p",detail,"caption"));
const pill=(label,key)=>el("span",label,"pill "+(key||""));
const table=(heads,rows)=>{const t=el("table",null,heads.length<=3?"compact-table":""),h=el("thead"),tr=el("tr");for(const a of heads)add(tr,el("th",a));add(h,tr);add(t,h);const body=el("tbody");for(const row of rows){const r=el("tr");for(const value of row){const d=el("td");if(value instanceof Node)d.append(value);else d.textContent=String(value??"ND");r.append(d)}body.append(r)}return add(el("div",null,"tablewrap"),add(t,body))};
let role="biomedical_manager",page="overview",step=7,state=initialState(),deviceId=devices[0].id,filter="all",timer=null,chat=[],audio=null,angle=28;
const accounts=Object.fromEntries(Object.keys(roles).map(id=>[id,true]));
const DEMO_PASSWORD="RoboCareDemo2026!";
const usernames={it_admin:"admin",biomedical_manager:"responsable",biomedical_technician:"technicien",clinical_staff:"medecin",operator:"manipulateur",midwife:"sage-femme",finance:"finance",procurement:"achats",supplier:"fournisseur"};
const seeded=Object.keys(roles).map((r,i)=>({id:"SIM-USR-"+String(i+1).padStart(2,"0"),username:usernames[r],role:r,seed:true}));
let registered=[],session=null,sessionLog=[],counter=0;
const directory=()=>[...seeded,...registered];
const isActive=a=>a.seed?accounts[a.role]:a.active;
const fmtTime=t=>new Date(t).toLocaleTimeString("fr-FR");
function recordSession(action,a){sessionLog.unshift({action,id:a.id,role:a.role,time:Date.now()});sessionLog=sessionLog.slice(0,100)}
function syncAccounts(){
 for(const opt of $("role").options)opt.disabled=!accounts[opt.value];
 const picker=$("login-account"),prior=picker.value;picker.replaceChildren();
 for(const a of directory()){
  const o=el("option",roles[a.role]+" · "+a.username+(isActive(a)?"":" (suspendu)"));o.value=a.id;o.disabled=!isActive(a);picker.append(o);
 }
 if(directory().some(a=>a.id===prior&&isActive(a)))picker.value=prior;
 else if(accounts.biomedical_manager)picker.value=seeded.find(a=>a.role==="biomedical_manager").id;
 updateLoginDescription();
}
function updateLoginDescription(){const a=directory().find(x=>x.id===$("login-account").value);$("login-description").textContent=a?roleDescriptions[a.role]:"Aucun compte disponible."}
function clearView(){if(stopEquipmentView){stopEquipmentView();stopEquipmentView=null;}disposeVideo();disposeMimii();stop();if(audio){audio.close().catch(()=>{});audio=null}chat=[];page="overview";filter="all";$("view").replaceChildren();$("feedback").textContent=""}
function signIn(a){
 if(!a||!isActive(a)){$("access-feedback").textContent="Compte indisponible.";return}
 if(session)recordSession("Déconnexion",session);
 clearView();session=a;role=a.role;recordSession("Connexion",a);
 $("session-account").textContent=a.username+" · "+a.id;$("session-role").textContent=roles[role];
 $("role").value=role;$("access-screen").hidden=true;$("workspace").hidden=false;
 $("signup-form").hidden=true;$("access-feedback").textContent="";render();
}
function signOut(){
 if(session)recordSession("Déconnexion",session);
 session=null;clearView();$("login-name").value="";$("login-password").value="";$("workspace").hidden=true;$("access-screen").hidden=false;syncAccounts();$("login-button").focus();
}
function note(s){$("feedback").textContent=s}
function stop(){if(timer!==null){clearInterval(timer);timer=null}}
function nav(){const root=$("nav");root.replaceChildren();for(const [id,title] of Object.entries(modules)){if(!canView(role,id))continue;const b=btn(title,()=>{stop();page=id;render();$("content").focus()});b.dataset.module=id;if(id===page)b.setAttribute("aria-current","page");root.append(b)}}
function heading(title,sub){return add(el("div"),el("h1",title),el("p",sub,"sub"))}
function deviceRows(rows){return rows.map(d=>[d.id,d.family,d.service,d.critical?"Prioritaire (scénario)":"Standard",pill(statusLabels[d.status],d.status),d.value===null?"ND":d.value+" / 100"])}
function fleetViewer(rows){
 const selected=rows.find(d=>d.id===deviceId)||rows[0];
 const panel=el("section",null,"card equipment-viewer");
 const picker=el("select");picker.id="viewer-device";picker.setAttribute("aria-label","Choisir un équipement 3D");
 for(const d of rows){const o=el("option",d.id+" · "+d.family);o.value=d.id;picker.append(o)}picker.value=selected.id;
 const stage=el("div",null,"scene-stage"),info=el("div",null,"scene-info"),slider=el("input");
 slider.type="range";slider.min="-180";slider.max="180";slider.value=angle;slider.id="scene-angle";slider.setAttribute("aria-label","Rotation de la vue 3D");
 const angleLabel=el("output",angle+"°");angleLabel.setAttribute("for","scene-angle");
 function redraw(){const d=rows.find(x=>x.id===picker.value)||rows[0];stage.replaceChildren(equipmentScene(d,angle));info.replaceChildren(el("strong",d.family),el("p",d.id+" · "+d.service,"caption"),pill(statusLabels[d.status],d.status),el("p","Indice abstrait : "+(d.value===null?"ND":d.value+" / 100"),"caption"));angleLabel.textContent=angle+"°"}
 picker.addEventListener("change",()=>{deviceId=picker.value;redraw()});
 slider.addEventListener("input",()=>{angle=Number(slider.value);redraw()});
 const reset=btn("Réinitialiser la vue",()=>{angle=28;slider.value=angle;redraw()},"secondary");
 panel.append(add(el("div",null,"paneltitle"),el("h2","Explorateur 3D du parc"),pill("Modèle schématique","gray")),picker,stage,add(el("div",null,"scene-control"),el("span","Rotation"),slider,angleLabel,reset),info,el("p","Géométrie illustrative générée localement. Pas de jumeau numérique calibré ni de modèle fabricant. Les états sont fictifs.","caption"));
 redraw();return panel;
}
function sourceEvidence(){
 const i=importEvidence.import;
 const src=el("a","Source UCI — AI4I 2020");src.href=importEvidence.source.url;src.target="_blank";src.rel="noopener noreferrer";
 return card("Qualité des données · AI4I S04",grid(metric("Lignes importées",i.nb_lignes.toLocaleString("fr-FR"),"Manifeste du projet"),metric("Acceptées",i.nb_acceptees.toLocaleString("fr-FR"),"Import réellement exécuté"),metric("Rejets",i.nb_rejetees,"Qualité d’ingestion"),metric("Défaillances étiquetées",339,"339 / 10 000 · rapport RCS-40")),el("p","3,39 % de labels de panne : jeu synthétique industriel publié, non clinique. Le manifeste ne décrit pas l’activité d’un hôpital.","caption"),src,el("p","SHA-256 : "+i.sha256,"log"));
}
function logDatasetCard(){
 const l=logEvidence;const source=el("a","Source Loghub — HDFS_2k.log");source.href="https://github.com/logpai/loghub/blob/master/HDFS/HDFS_2k.log";source.target="_blank";source.rel="noopener noreferrer";
 return card("Journaux techniques — Loghub HDFS",grid(metric("Lignes analysées",l.rows.toLocaleString("fr-FR"),"Échantillon public de recherche"),metric("INFO",l.levels.INFO.toLocaleString("fr-FR"),"96 % des lignes"),metric("WARN",l.levels.WARN,"4 % des lignes")),table(["Niveau","Nombre","Part"],[["INFO",l.levels.INFO,"96 %"],["WARN",l.levels.WARN,"4 %"]]),el("p","Logs système non médicaux ; aucun message brut ni identifiant réseau affiché. Analyse agrégée, pas de diagnostic de panne.","caption"),source,el("p","Git blob SHA-1 : "+l.blob,"log"),el("p",l.citation,"caption"));
}
function catalogView(){
 const rows=sourceCatalog.map(([id,name,mod,status,volume,rights,url])=>{const link=el("span",name);if(url){const a=el("a",name);a.href=url;a.target="_blank";a.rel="noopener noreferrer";return [id,a,mod,status,volume,rights]}return [id,link,mod,status,volume,rights]});
 return card("Catalogue des sources et droits",el("p","Les références recensées ne sont pas toutes ingérées. La mise en production exige les données, les droits et les validations propres à chaque famille.","caption"),table(["ID","Source","Modalité","État","Volume / preuve","Droits et limites"],rows));
}
function visibleEquipment(r,rows){if(["clinical_staff","operator"].includes(r))return rows.filter(d=>d.service==="Radiologie");if(r==="midwife")return rows.filter(d=>["Maternité","Néonatologie"].includes(d.service));return rows}
const documentaryPhotos={"SIM-001":{"title":"Dräger Evita 2 dura — photographie documentaire","author":"Hanno H. Endres","license":"CC BY-SA 3.0","source":"https://commons.wikimedia.org/wiki/File:Draeger_evita_dura_respirator.jpg","sha256":"ed2496fdfc135cea77f2400c8aa98e57f6e2fa444cd87fabcb1504dfd34d61d5"},"SIM-002":{"title":"Incubateur — photographie documentaire","author":"Amuzujoe","license":"CC BY-SA 4.0","source":"https://commons.wikimedia.org/wiki/File:Incubator_04.jpg","sha256":"6ac49752228e08ff395dd698f0b9458b7b635d3c1f6a0484a20aa43105a497c9"},"SIM-005":{"title":"Scanner CT — composants internes","author":"ChumpusRex ; source Commons importée par Bjecas","license":"CC BY-SA 3.0","source":"https://commons.wikimedia.org/wiki/File:Ct-internals.jpg","sha256":"24f3968c96f491f8d8cc368402471bef50bea972c34f81ba8ae2b3b43b004ce7"}};
function prototypeReplay(i){const start=performance.now(),rows=visibleEquipment(role,equipmentAt(i));return {scope:"synthetic_replay_not_live",step:i,snapshot_utc:new Date().toISOString(),devices:rows.map((d,j)=>({...d,events:d.sequence.slice(0,i+1).map((v,n)=>{const received=Date.UTC(2026,0,1,10,0,n*2),lag=80+Number(d.id.slice(-2))*17+n*11;return {sequence:n,event_utc:new Date(received-lag).toISOString(),received_utc:v==null?null:new Date(received).toISOString(),simulated_latency_ms:v==null?null:lag,value:v,status:v==null?"gray":v>=75?"red":v>=40?"orange":"green",log:v==null?"fixture absente":"fixture reçue"}}),documentary_photo:documentaryPhotos[d.id]?{...documentaryPhotos[d.id],path:"media/"+d.id+".jpg"}:null,documentary_media:["it_admin","biomedical_manager","biomedical_technician"].includes(role)?(d.id==="SIM-004"?[{id:"MRI-PHANTOM-01",nature:"documentaire réel, fantôme hors scanner",path:"media/MRI-PHANTOM-01.webm",source:"https://commons.wikimedia.org/wiki/File:Motion_Phantom_in_Head_Coil_of_MR_Scanner.ogv",license:"CC BY-SA 3.0"}]:d.id==="SIM-005"?[{id:"CT-VID-01",nature:"documentaire réel, sans audio",path:"media/CT-VID-01.webm",source:"https://commons.wikimedia.org/wiki/File:CT-Rotation.ogv",license:"CC BY-SA 3.0"}]:[]):[]})),server_processing_ms:Math.round((performance.now()-start)*1000)/1000}}
let stopEquipmentView=null;
function attachEquipment(root){const panel=el("section",null,"card");panel.id="equipment-monitor";root.append(panel);stopEquipmentView=mountEquipmentMonitor(panel,prototypeReplay,{static:true,deviceId:deviceId})}

function overview(root){const rows=visibleEquipment(role,equipmentAt(step)),d=distribution(rows);root.append(heading("Vue d’ensemble",roles[role]+" — "+roleDescriptions[role]));
 if(role==="it_admin"){root.append(card("Vue transverse des métiers — lecture seule",table(["Métier","Responsabilité"],Object.entries(roleDescriptions).map(([k,v])=>[roles[k],v])),el("p","Aucune validation métier à la place du titulaire.","caption")));root.append(grid(metric("Comptes",directory().length,"Annuaire de démo"),metric("Actifs",directory().filter(isActive).length,"Comptes disponibles"),metric("Sessions ouvertes",session?1:0,"Dans cet onglet"),metric("Événements",sessionLog.length,"Journal de session")),btn("Gérer les utilisateurs",()=>{page="admin";render()}))}
 if(canView(role,"models"))root.append(sourceEvidence());
 if(canView(role,"fleet")){root.append(grid(metric("Équipements fictifs",rows.length,"Inventaire pédagogique"),metric("État critique simulé",d.red,"À qualifier par un humain"),metric("À surveiller",d.orange,"Scénarios abstraits"),metric("Non évaluables",d.gray,"ND n’est jamais normal")),add(el("div",null,"overview-panels"),fleetViewer(rows),card("État du parc",table(["État","Nombre"],Object.entries(d).map(([k,v])=>[pill(statusLabels[k],k),v])),btn("Consulter le parc",()=>{page="fleet";render()},"secondary"))))}
 root.append(grid(...Object.entries(modules).filter(([id])=>id!=="overview"&&canView(role,id)).map(([id,title])=>card(title,el("p","Module de démonstration selon le profil.","caption"),btn("Ouvrir",()=>{page=id;render()},"secondary")))));
}
function fleet(root){const rows=visibleEquipment(role,equipmentAt(step));attachEquipment(root);root.append(heading("Parc d’équipements","Inventaire simulé : criticité métier et état de surveillance sont deux informations distinctes."));const s=el("select");s.setAttribute("aria-label","Filtrer les états");for(const k of ["all",...Object.keys(statusLabels)]){const o=el("option",k==="all"?"Tous les états":statusLabels[k]);o.value=k;s.append(o)}s.value=filter;s.addEventListener("change",()=>{filter=s.value;render()});root.append(fleetViewer(rows),add(el("div",null,"toolbar"),s,btn("Scénario suivant",()=>{step=(step+1)%8;render()},"secondary")),table(["Identifiant","Famille","Service","Criticité","État","Indice abstrait"],deviceRows(rows.filter(d=>filter==="all"||d.status===filter))),card("Règles de classification",el("p","Indice abstrait fictif : normal 0–39, vigilance 40–74, critique 75–100. Absent ou invalide = gris. Ces valeurs ne sont pas des seuils physiques ou des critères médicaux."),el("p","La prévision de panne et la durée de vie restante sont ND : il manque des séries temporelles réelles annotées.","muted")))}
function svgPlot(values,kind="sequence"){const ns="http://www.w3.org/2000/svg",s=document.createElementNS(ns,"svg");s.setAttribute("viewBox","0 0 600 200");s.setAttribute("role","img");s.setAttribute("aria-label",kind==="audio"?"Onde sonore synthétique":"Série d’indices synthétiques");s.classList.add("chart");const draw=(tag,attrs)=>{const x=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))x.setAttribute(k,v);s.append(x);return x};
 for(let i=0;i<5;i++)draw("line",{x1:30,y1:20+i*40,x2:570,y2:20+i*40,stroke:"#dce7eb"});
 if(kind==="sequence"){for(const v of [40,75])draw("line",{x1:30,x2:570,y1:180-1.6*v,y2:180-1.6*v,stroke:"#b97424","stroke-dasharray":"5 5"});for(const v of [0,25,50,75,100]){const n=draw("text",{x:24,y:184-1.6*v,"text-anchor":"end","font-size":9,fill:"#526978"});n.textContent=v}for(let i=0;i<values.length;i++){const n=draw("text",{x:30+i*540/Math.max(1,values.length-1),y:194,"text-anchor":"middle","font-size":10,fill:"#526978"});n.textContent="T"+i}}
 let prev=null;values.forEach((v,i)=>{if(v===null){prev=null;return}const x=30+i*540/Math.max(1,values.length-1),y=180-1.6*v;if(prev)draw("line",{x1:prev[0],y1:prev[1],x2:x,y2:y,stroke:"#086f70","stroke-width":3});if(kind==="sequence")draw("circle",{cx:x,cy:y,r:5,fill:"#086f70"});prev=[x,y]});return s}
function disposeMimii(){for(const url of mimiiUrls)URL.revokeObjectURL(url);mimiiUrls=[];}
let mimiiUrls=[];
function audibleWav(bytes,amplified){
 const copy=bytes.slice();
 if(!amplified)return copy;
 const v=new DataView(copy.buffer,copy.byteOffset,copy.byteLength);
 if(copy.length!==320044||v.getUint32(0)!==0x52494646||v.getUint32(36)!==0x64617461||v.getUint32(40,true)!==320000)throw Error("WAV non conforme");
 // Same fixed gain for both recordings, bounded by full scale. Original bytes and scientific statistics untouched.
 for(let i=44;i<copy.length;i+=2){v.setInt16(i,Math.max(-32768,Math.min(32767,12*v.getInt16(i,true))),true)}
 return copy;
}
function audiblePlayer(player,bytes,urls){
 const label=document.createElement("label"),select=document.createElement("select");
 label.textContent="Niveau d’écoute : ";select.setAttribute("aria-label","Niveau d’écoute");
 for(const [value,title] of [["boost","Amplifié ×12 (+21,6 dB)"],["original","Original (niveau source)"]]){const opt=document.createElement("option");opt.value=value;opt.textContent=title;select.append(opt)}
 let url;
 function setSource(){player.pause();if(url){URL.revokeObjectURL(url);const i=urls.indexOf(url);if(i>=0)urls.splice(i,1)}url=URL.createObjectURL(new Blob([audibleWav(bytes,select.value==="boost")],{type:"audio/wav"}));urls.push(url);player.src=url;player.volume=0.35;}
 select.addEventListener("change",setSource);setSource();label.append(select);return label;
}
const biomedicalVideos=[
 {id:"MRI-AV-01",title:"IRM — sons dans la salle d’examen",brand:"GE Signa Excite HDxt (référence associée ; modèle de chaque séquence à confirmer)",source:"MRIPETCTSOURCE / Medical Imaging Source",url:"https://www.youtube.com/watch?v=tHdIv0sUJRI",embed:"https://www.youtube-nocookie.com/embed/tHdIv0sUJRI",description:"Enregistrement en salle d’IRM et analyse fréquentielle. Vidéo documentaire ; pas une mesure de notre parc.",kind:"embed"},
 {id:"PUMP-AV-01",title:"Pompe à perfusion — alarme Infusomat Space",brand:"B. Braun · Infusomat Space",source:"B. Braun Colombia",url:"https://www.youtube.com/watch?v=tXhrgg35F_4",embed:"https://www.youtube-nocookie.com/embed/tXhrgg35F_4",description:"Présentation d’une alarme par le fabricant. Bande-son originale, commentaire éventuel ; pas un dataset de panne.",kind:"embed"},
 {id:"CT-VID-01",title:"Scanner CT — rotation du portique",brand:"Fabricant et modèle : ND",source:"Hellerhoff avec R. Markwitz · CC BY-SA 3.0",url:"https://commons.wikimedia.org/wiki/File:CT-Rotation.ogv",embed:"media/CT-VID-01.webm",description:"90,44 s · vidéo locale, sans piste audio à la source. Transcodage VP9, licence conservée ; pas un enregistrement de bruit.",kind:"native"},
 {id:"MRI-PHANTOM-01",title:"IRM — dispositif mécanique de test (fantôme)",brand:"Fabricant et modèle : ND",source:"Biomedizinische NMR Forschungs GmbH · CC BY-SA 3.0",url:"https://commons.wikimedia.org/wiki/File:Motion_Phantom_in_Head_Coil_of_MR_Scanner.ogv",embed:"media/MRI-PHANTOM-01.webm",description:"10 s · dispositif de test placé dans une antenne de tête hors scanner. Vidéo et son natif synchronisés, transcodage VP9/Opus ; bruit exclusif non certifié.",kind:"native"}
];
function buildVideoLibrary(root){
 root.replaceChildren();
 for(const entry of biomedicalVideos){
  const card=document.createElement("article"),h=document.createElement("h3"),meta=document.createElement("p"),description=document.createElement("p"),button=document.createElement("button"),stage=document.createElement("div"),ref=document.createElement("a");
  card.className="biomedical-video-card";h.textContent=entry.title;meta.textContent=entry.brand+" · "+entry.source;description.textContent=entry.description;button.type="button";button.textContent="Lire dans RoboCare";button.dataset.videoId=entry.id;stage.className="biomedical-video-stage";ref.href=entry.url;ref.target="_blank";ref.rel="noopener noreferrer";ref.textContent="Source / attribution";
  if(entry.kind==="native"){const player=document.createElement("video");player.controls=true;player.preload="metadata";player.playsInline=true;player.src=entry.embed;player.dataset.videoId=entry.id;player.setAttribute("aria-label",entry.title);player.volume=0.5;stage.append(player);button.hidden=true;}
  button.addEventListener("click",()=>{
   if(stage.childElementCount){stage.replaceChildren();button.textContent="Lire dans RoboCare";return;}
   // Explicit user action only; no external media loaded during ordinary navigation.
   if(entry.kind==="embed"){const frame=document.createElement("iframe");frame.title=entry.title;frame.src=entry.embed+"?rel=0";frame.allow="encrypted-media; picture-in-picture; fullscreen";frame.allowFullscreen=true;frame.referrerPolicy="strict-origin-when-cross-origin";stage.append(frame);}
   else{const player=document.createElement("video");player.controls=true;player.preload="metadata";player.playsInline=true;player.src=entry.embed;stage.append(player);}
   button.textContent="Fermer le lecteur";
  });
  card.append(h,meta,description,button,stage,ref);
  if(entry.kind==="native"){const license=document.createElement("a");license.href="https://creativecommons.org/licenses/by-sa/3.0/";license.target="_blank";license.rel="noopener noreferrer";license.textContent="Licence CC BY-SA 3.0";card.append(document.createTextNode(" · "),license);}
  root.append(card);
 }
}
function mimiiCard(){
 const list=el("div",null,"real-audio-list");const button=btn("Charger les enregistrements MIMII",()=>{disposeMimii();list.replaceChildren();for(const s of mimiiSamples.samples){const a=el("audio");a.controls=true;a.preload="metadata";const bytes=Uint8Array.from(atob(s.base64),c=>c.charCodeAt(0));const gain=audiblePlayer(a,bytes,mimiiUrls);const details=el("details");details.append(el("summary","Provenance"),el("p","SHA-256 : "+s.sha256,"log"));list.append(add(el("section",null,"recording"),el("strong",s.condition==="normal"?"Normal — label source":"Anormal — label source"),el("p",s.duration_seconds+" s · "+s.sample_rate+" Hz · RMS "+s.rms.toFixed(6),"caption"),gain,a,details));}},"secondary");
 const refs=el("div",null,"toolbar");for(const [label,url] of [["MIMII — source",mimiiSamples.source_url],["Sous-ensemble WSU",mimiiSamples.derived_source],["Licence CC BY-SA 4.0",mimiiSamples.license_url]]){const a=el("a",label);a.href=url;a.target="_blank";a.rel="noopener noreferrer";refs.append(a);}
 return card("Enregistrements acoustiques MIMII",el("p","Deux WAV réels issus d’un ventilateur industriel, 10 secondes chacun. Écoute amplifiée ×12 par défaut à volume modéré ; original disponible. Les mesures restent celles des fichiers originaux. Aucun lien avec les équipements médicaux fictifs du parc. Pas de prédiction ni de diagnostic.","caption"),button,list,refs,el("p",mimiiSamples.authors+" · "+mimiiSamples.changes,"caption"));
}
function videoReviewCard(){
 const library=el("div",null,"biomedical-library");library.id="biomedical-library";buildVideoLibrary(library);
 const picker=el("input");picker.type="file";picker.accept="video/mp4,video/webm,video/ogg";picker.id="av-file";picker.setAttribute("aria-label","Choisir une vidéo autorisée");
 const player=el("video");player.controls=true;player.preload="metadata";player.playsInline=true;player.hidden=true;
 const status=el("p","Aucun média sélectionné.","caption");status.setAttribute("role","status");
 const fields=el("div",null,"video-fields");for(const [id,label] of [["av-brand","Fabricant / logo visible"],["av-model","Modèle / référence"],["av-observation","Observation du fonctionnement"]]){const l=el("label",label),i=el("input");i.id=id;i.type="text";i.maxLength=100;i.placeholder="ND — à observer";l.append(i);fields.append(l)}
 picker.addEventListener("change",()=>{disposeVideo();player.hidden=true;const f=picker.files[0];if(!f)return;if(!["video/mp4","video/webm","video/ogg"].includes(f.type)||f.size>50*1024*1024){status.textContent="Format ou taille non autorisés (50 Mo maximum).";return}videoUrl=URL.createObjectURL(f);player.src=videoUrl;player.hidden=false;status.textContent="Lecture locale du média sélectionné — contenu non certifié."});
 player.addEventListener("loadedmetadata",()=>{status.textContent="Durée : "+player.duration.toFixed(1)+" s · "+player.videoWidth+" × "+player.videoHeight+" px · piste audio originale si présente. Fabricant et état à vérifier."});
 player.addEventListener("error",()=>{status.textContent="Vidéo illisible dans ce navigateur.";});
 const clear=btn("Retirer la vidéo",()=>{player.pause();player.removeAttribute("src");player.load();disposeVideo();picker.value="";player.hidden=true;fields.querySelectorAll("input").forEach(i=>i.value="");status.textContent="Aucun média sélectionné."},"secondary");
 const a=el("a","IRM GE Signa Excite HDxt — vidéo et analyse sonore (référence externe)");a.href="https://www.medicalimagingsource.com/mri-sounds-inside-scan-room-with-audio-analyzer";a.target="_blank";a.rel="noopener noreferrer";
 return card("Inspection audiovisuelle — vidéo et son synchronisés",el("p","Sélectionnez un enregistrement autorisé, sans patient ni personne identifiable. La vidéo reste dans le navigateur : aucun transfert, aucune analyse automatique. Le son est celui du fichier, jamais un son ajouté.","caption"),el("h3","Vidéos biomédicales intégrées"),el("p","Deux vidéos WebM incluses dans RoboCare ; les deux autres utilisent les lecteurs officiels sur clic (Internet nécessaire). Sources et licences séparées des lecteurs.","caption"),library,el("h3","Importer un média local"),picker,player,status,fields,clear,el("p","Référence biomédicale externe ; droits de redistribution et contenu intégral à vérifier. Le fichier CNC est uniquement un test technique du lecteur. Les informations saisies sont des observations de démonstration.","caption"));
}
let videoUrl=null;
function disposeVideo(){if(videoUrl){URL.revokeObjectURL(videoUrl);videoUrl=null;}}

function signals(root){const d=equipmentAt(step).find(x=>x.id===deviceId);attachEquipment(root);root.append(heading("Contrôle intelligent des données","Parc fictif, mesures synthétiques et enregistrements industriels MIMII séparés. Aucune acquisition de capteur hospitalier."));const s=el("select");s.setAttribute("aria-label","Équipement à visualiser");for(const x of devices){const o=el("option",x.id+" · "+x.family);o.value=x.id;s.append(o)}s.value=deviceId;s.addEventListener("change",()=>{deviceId=s.value;render()});const flow=btn(timer?"Mettre en pause le flux fictif":"Lire le flux fictif",()=>{if(timer)stop();else timer=setInterval(()=>{step=(step+1)%8;render()},1100);render()},"secondary");root.append(add(el("div",null,"toolbar"),s,flow),card(d.family+" — indices T0 à T"+step,svgPlot(d.sequence.slice(0,step+1)),pill(statusLabels[d.status],d.status),el("p","Valeurs abstraites, pas de timestamps de télémétrie réelle. Provenance : fixture originale core.mjs, usage pédagogique.","caption")));
 const wave=Array.from({length:100},(_,i)=>50+23*Math.sin(i*.65)+9*Math.sin(i*1.9));
 const sound=btn("Écouter le signal synthétique",async()=>{try{if(audio)await audio.close();audio=new AudioContext();await audio.resume();const o=audio.createOscillator(),g=audio.createGain();o.frequency.value=220;g.gain.value=.025;o.connect(g).connect(audio.destination);o.start();o.stop(audio.currentTime+.7);o.onended=()=>{audio?.close().catch(()=>{});audio=null};note("Son de test généré localement, pas un enregistrement de machine.")}catch{note("Lecture audio non disponible sur ce navigateur.")}},"secondary");
 const picture=svgPlot([19,24,42,38,53,47,62,54]);picture.setAttribute("aria-label","Capture graphique synthétique d’un écran de test");
 root.append(videoReviewCard(),mimiiCard());
 root.append(grid(card("Audio simulé",svgPlot(wave,"audio"),sound,el("p","Onde illustrative et son de test local ; aucun microphone.","caption")),card("Capture visuelle simulée",picture,el("p","Capture schématique générée à partir d’indices fictifs, aucune image clinique.","caption")),card("Journal technique fictif",el("pre","["+d.id+"] mesure="+(d.value??"ND")+"\nqualité="+(d.status==="gray"?"insuffisante":"fixture valide")+"\nsource=synthetic-fixture-v1\naction=revue humaine","log")),card("Qualité et provenance",table(["Contrôle","Résultat de la fixture"],[["Complétude",d.value===null?"Rejet/ND":"Présente"],["Unité","Indice abstrait 0–100"],["Licence","Fixture originale"],["Données patient","Aucune"],["Prévision","ND"]]))));
}
function workflow(root,kind){const purchase=kind==="purchase",mod=purchase?"purchase":"alerts";root.append(heading(purchase?"Achats, devis et budget":"Alertes et interventions",purchase?"Parcours de remplacement fictif : décision technique, finance, achats et fournisseur. Aucun achat ni paiement.":"Parcours humain fictif. La plateforme n’actionne aucun équipement."));if(!purchase){const red=equipmentAt(step).filter(d=>d.status==="red");root.append(card("Alertes critiques simulées",red.length?table(["Équipement","Famille","État"],red.map(d=>[d.id,d.family,pill("Critique simulé","red")])):el("p","Aucun scénario rouge à cette étape."),el("p","Les scénarios gris exigent un contrôle de disponibilité des données.","muted")))}
 const phases=purchase?["technical_review","technical_approved","financial_approved","requested","submitted"]:["new","reported","qualified","technically_validated","recorded"];
 // Supplier sees only assigned demo quote after it is requested, not technical or financial detail.
 if(purchase&&role==="supplier"&&!["requested","submitted"].includes(state.purchase)){root.append(card("Devis attribué",el("p","Aucune demande de devis disponible pour ce fournisseur fictif.")));return}
 const a=nextAction(state,kind,role),current=state[kind],steps=el("div",null,"steps");for(const p of (role==="supplier"?["requested","submitted"]:phases))steps.append(el("span",stateLabels[p],p===current?"active":""));
 root.append(card(purchase?"Dossier SIM-REMPLACEMENT":"Dossier SIM-INCIDENT",pill(stateLabels[current]),el("p",purchase?"Équipement associé : SIM-001 · respirateur fictif. Dossier distinct du signalement ; aucun achat déclenché automatiquement.":"Équipement associé : SIM-001 · respirateur fictif. Les actions portent sur le dossier de maintenance uniquement.","caption"),steps,el("p",a?"Action autorisée pour le profil de démonstration actuel.":"Aucune transition disponible pour ce profil à cette étape.","muted"),...(a?[btn(actionLabels[a],()=>{try{state=advance(state,kind,role,a);render();note("Transition fictive enregistrée dans le journal de démonstration.")}catch(e){note(e.message)}})]:[])));
 const events=state.events.filter(e=>e.kind===kind&&(role!=="supplier"||e.role==="supplier"||e.action==="request_quote"));root.append(card("Historique fictif",events.length?table(["Trace","Rôle","Action","État","UTC"],events.map(e=>[e.id,roles[e.role],actionLabels[e.action],stateLabels[e.after],e.utc])):el("p","Aucun événement pour ce dossier.")));
 if(purchase&&role!=="supplier")root.append(grid(metric("Budget réel","ND","Aucune facture ni engagement"),metric("Devis réel","ND","Pas de prix inventé"),metric("Décision","Humaine","Aucune commande automatique")));
}
function assistant(root){root.append(heading("Assistant documentaire","Interface conversationnelle de démonstration. Recherche sur quatre fiches fictives, réponses déterministes — aucun LLM appelé."));const area=el("div",null,"card chat"),history=el("div");history.id="chat-history";for(const turn of chat){history.append(add(el("div",null,"chatline user"),el("strong","Vous — scénario"),el("p",turn.q)),add(el("div",null,"chatline"),el("strong","RoboCare — réponse fictive sourcée"),el("p",turn.r.text),el("p",turn.r.sources.length?turn.r.sources.join(" ; "):"Abstention · aucune source","caption")))}area.append(history);const send=q=>{const r=reply(q,role);chat.push({q:questions.includes(q)?q:"Question hors scénario (non conservée)",r});if(chat.length>10)chat.shift();render()};const buttons=el("div",null,"toolbar");for(const q of questions)buttons.append(btn(q,()=>send(q),"secondary"));area.append(buttons);const input=el("input");input.id="question";input.maxLength=200;input.placeholder="Question de démonstration (aucune donnée réelle)";input.setAttribute("aria-label","Question de démonstration");const sendBtn=btn("Envoyer",()=>{send(input.value)});input.addEventListener("keydown",e=>{if(e.key==="Enter")send(input.value)});area.append(input,add(el("div",null,"toolbar"),sendBtn,btn("Effacer la conversation",()=>{chat=[];render()},"secondary")),el("p","Les entrées hors des quatre questions sont refusées sans les conserver. Aucun transfert, aucun historique serveur, aucune recommandation clinique.","caption"));root.append(area,card("Corpus accessible",table(["Référence","Titre"],docs.map(d=>[d.id,d.title]))))}
function models(root){root.append(heading("Modèles IA et parc de données","Sources, preuves d’ingestion et résultats scientifiques versionnés."),sourceEvidence(),logDatasetCard(),catalogView(),grid(metric("J1 · Diffusion","DDPM","Rejeux historiques synthétiques"),metric("J2 · Multi-LLM","ND","Inférence dans Pages indisponible"),metric("Data leakage","À valider","Gel train/validation/test avant expérimentation")),card("J1 — résultats techniques historiques",table(["Approche","F1","Périmètre"],[["MAD","0,5743","Signaux artificiels"],["DDPM · 20 mises à jour","0,1867","Échec historique"],["DDPM · 250 mises à jour","0,9771","Démonstrateur historique"]]),el("p","Même jeu artificiel connu, pas d’évaluation prospective ni de preuve biomédicale.","caption")),card("J2 — architectures à comparer",table(["Architecture","État dans Pages","Preuves attendues"],[["Mono-A","Non exécuté","Qualité, latence, coût"],["Mono-B","Non exécuté","Même workload"],["Routing / cascade","Non exécuté","Non-régression, refus, énergie"],["RAG","Corpus UI fictif distinct","Citations, fidélité, Recall@K"]])) ,card("Modèles par famille critique — stratégie candidate",table(["Famille","Données nécessaires","J1 / J2 proposés","État"],[["Respirateur","Séries horodatées, journaux fabricant autorisés","Détection de dérive + assistant documentaire","ND réel"],["Incubateur","Séries et événements datés, documentation autorisée","Contrôle qualité + détection candidate + RAG","ND réel"],["Pompe à perfusion","Événements techniques, historique de maintenance","Baseline et diffusion à comparer ; RAG sourcé","ND réel"]]),el("p","Aucun LLM ne prédit seul une panne, ni ne définit les seuils de sécurité. Les modèles et critères doivent être évalués séparément par famille, fabricant et contexte ; pas de prévision sans données temporelles autorisées.","caption")),card("Registre des sources",table(["Source","Modalité","Statut / droits"],[["Fixtures UI","Texte, son, graphique, série","Originales et fictives"],["AI4I S04","Tabulaire","Industriel non médical — CC BY 4.0 (UCI)"],["DDPM historique","Signaux artificiels","Preuves J1, pas clinique"],["Corpus J2","Texte fictif","Gel scientifique attendu"],["OpenICE / MAUDE / autres","Candidats","Accès, droit et représentativité à vérifier"]])));}
function monitor(root){root.append(heading("Monitoring et LLMOps","Les résultats CI historiques sont distincts des compteurs fictifs de cette page."),grid(metric("Événements de session",state.events.length,"Parcours fictif courant"),metric("API métier p95","1,181 / 5,185 ms","CI historique, concurrence 1 / 5"),metric("Inférence LLM","ND","Aucun moteur sur GitHub Pages"),metric("Disponibilité clinique","ND","Non mesurée")),card("Preuves techniques existantes",table(["Contrôle","Résultat","Portée"],[["Charge API","40/40 succès, 0 erreur","CI locale, 20 par palier"],["Panne stockage","OPEN → RESOLVED","SQLite de démo"],["Rollback","PASS","Deux versions du MVP local"],["Charge LLM","ND","Moteur non connecté"],["Optimisation J2","ND","Avant/après à exécuter"]]),el("p","Sources : runs 47546782095 et 47550905648 du dépôt. Les valeurs sont des mesures historiques, pas des mesures de ce site.","caption")),card("Objectifs TP09 (proposés)",table(["SLI","SLO candidat","Résultat"],[["P95 alerting","≤ 1 s après ingestion","ND"],["P95 LLM","≤ 8 s","ND"],["Qualité métier","≥ 95 %","ND"],["Refus obligatoires","100 % des cas testés","ND"]]),el("p","NO-GO inférence sur ce site statique. Pas de SLA contractuel.","muted")))}
function cost(root){root.append(heading("FinOps, Green AI et valeur métier","Calcul de dimensionnement pédagogique, sans budget réel ni économie garantie."),grid(metric("Dépenses observées","ND","Justificatifs à collecter"),metric("Coût par succès","ND","Coût complet et succès validés requis"),metric("Énergie / CO₂e","ND","Frontière et mesure requises"),metric("ROI","ND","Gains réels non établis")),card("Hypothèses TP09",table(["Indicateur","Hypothèse pédagogique"],[["Utilisateurs actifs / jour",1000],["Requêtes / utilisateur",10],["Requêtes / mois (30 j)","300 000"],["Débit moyen heure de pointe (20 %)","0,556 req/s"],["API vs GPU","150 € vs 120 € — exemple, pas facture"],["Disponibilité, MTBF, MTTR","ND — historiques datés requis"]]),el("p","Le coût et l’énergie ne sont jamais déduits de la latence. La télémétrie du parc ne doit pas déclencher systématiquement une requête LLM.","caption")))}
function accountDirectory(){
 const container=el("div",null,"account-list");
 const search=el("input");search.type="search";search.placeholder="Filtrer par identifiant ou rôle";search.setAttribute("aria-label","Rechercher un profil fictif");search.id="account-search";
 const refresh=()=>{
  const q=search.value.trim().toLocaleLowerCase("fr");
  const rows=directory().filter(a=>(a.id+" "+a.username+" "+roles[a.role]).toLocaleLowerCase("fr").includes(q)).map(a=>{
   const active=isActive(a);
   const action=btn(active?"Suspendre":"Réactiver",()=>{if(a.seed)accounts[a.role]=!active;else a.active=!active;recordSession(active?"Compte suspendu":"Compte réactivé",a);syncAccounts();refresh();note("Compte de démonstration mis à jour.");},"secondary");
   action.disabled=a.role==="it_admin";action.setAttribute("aria-label",(active?"Suspendre ":"Réactiver ")+roles[a.role]+(a.seed?"":" "+a.id));
   return [a.id+" · "+a.username,roles[a.role],a.seed?"Préconfiguré":"Inscription démo",pill(active?"Actif":"Suspendu",active?"green":"gray"),action];
  });
  container.replaceChildren(table(["Identifiant","Profil","Origine","État","Action"],rows));
 };
 search.addEventListener("input",refresh);refresh();
 return card("Gestion des utilisateurs",el("p","Comptes de démonstration en mémoire ; identifiants fictifs et mot de passe public uniquement. Les suspensions bloquent l’ouverture de session dans cette interface ; elles ne sont pas une sécurité serveur.","caption"),search,container);
}
function admin(root){
 const sessions=()=>table(["Heure locale","Compte","Profil","Événement"],sessionLog.map(s=>[fmtTime(s.time),s.id,roles[s.role],s.action]));
 root.append(heading("Administration","Comptes, droits et sessions du portail de démonstration."),grid(metric("Comptes enregistrés",directory().length,"Annuaire local"),metric("Comptes actifs",directory().filter(isActive).length,"Non suspendus"),metric("Sessions ouvertes",session?1:0,"Cet onglet uniquement"),metric("Connexions",sessionLog.filter(s=>s.action==="Connexion").length,"Depuis le chargement")),accountDirectory(),card("Journal des sessions",sessions(),el("p","Journal local, réinitialisé au rechargement. Aucun suivi des visiteurs réels.","caption")),card("Rôles et autorisations",table(["Profil","Responsabilité","Modules visibles"],Object.entries(roles).map(([r,n])=>[n,roleDescriptions[r],Object.keys(modules).filter(m=>canView(r,m)).map(m=>modules[m]).join(" · ")]))),card("Sécurité et readiness",table(["Exigence","Statut"],[["Données patient / secrets","Interdits"],["Authentification institutionnelle","Non implémentée sur Pages"],["Contrôle d'accès serveur","MVP local #53"],["Déploiement hospitalier","NO-GO"]]),el("p","Un administrateur IT ne valide pas les actes de maintenance ou les dépenses.","caption")));
}
function render(){if(stopEquipmentView){stopEquipmentView();stopEquipmentView=null;}disposeVideo();disposeMimii();if(!session)return;if(!canView(role,page))page="overview";nav();$("section-name").textContent=modules[page];$("clock").textContent="Scénario T"+step;const root=$("view");root.replaceChildren();({overview,fleet,signals,alerts:r=>workflow(r,"incident"),purchase:r=>workflow(r,"purchase"),assistant,models,monitor,cost,admin}[page])(root)}
const select=$("role");
for(const [id,title] of Object.entries(roles)){
 const o=el("option",title);o.value=id;select.append(o);
 if(id!=="it_admin"){const r=el("option",title);r.value=id;$("signup-role").append(r)}
}
$("login-account").addEventListener("change",updateLoginDescription);
$("fill-demo").addEventListener("click",()=>{const a=directory().find(x=>x.id===$("login-account").value);if(a&&isActive(a)){$("login-name").value=a.username;$("login-password").value=DEMO_PASSWORD;$("login-name").focus()}});
$("login-form").addEventListener("submit",e=>{
 e.preventDefault();const name=$("login-name").value.trim().toLowerCase(),pass=$("login-password").value;
 $("login-password").value="";
 const a=directory().find(x=>x.username===name);
 if(!a||!isActive(a)||pass!==DEMO_PASSWORD){$("access-feedback").textContent="Identifiant ou mot de passe incorrect, ou compte suspendu.";return}
 signIn(a);
});
$("signup-toggle").addEventListener("click",()=>{$("signup-form").hidden=!$("signup-form").hidden});
function describeSignup(){$("signup-description").textContent=roleDescriptions[$("signup-role").value]||""}
$("signup-role").addEventListener("change",describeSignup);
$("signup-form").addEventListener("submit",e=>{
 e.preventDefault();const r=$("signup-role").value,name=$("signup-name").value.trim().toLowerCase(),pass=$("signup-password").value;
 $("signup-password").value="";
 if(!/^[a-z0-9][a-z0-9_-]{2,39}$/.test(name)||directory().some(a=>a.username===name)){$("access-feedback").textContent="Choisissez un identifiant fictif unique (3 à 40 lettres, chiffres, tirets).";return}
 if(pass!==DEMO_PASSWORD||!Object.hasOwn(roles,r)||r==="it_admin"||registered.length>=50){$("access-feedback").textContent="Utilisez le mot de passe public et un métier autorisé.";return}
 const a={id:"SIM-NEW-"+String(++counter).padStart(3,"0"),username:name,role:r,seed:false,active:true};
 registered.push(a);recordSession("Compte créé",a);syncAccounts();$("signup-name").value="";signIn(a);
});
$("logout").addEventListener("click",signOut);
$("reset").addEventListener("click",()=>{clearView();state=initialState();step=7;deviceId=devices[0].id;angle=28;for(const id of Object.keys(accounts))accounts[id]=true;registered=[];counter=0;sessionLog=[];session=null;signOut();$("access-feedback").textContent="Démonstration réinitialisée."});
window.addEventListener("pagehide",()=>{stop();disposeMimii();disposeVideo()});
for(const [id,family,angle] of [["background-ct","Scanner",28],["background-monitor","Moniteur multiparamétrique",-25],["background-pump","Pompe à perfusion",35]]){
 $(id).append(equipmentScene({family},angle));
}
describeSignup();syncAccounts();$("startup-status").hidden=true;$("login-button").disabled=false;$("signup-toggle").disabled=false;document.documentElement.dataset.portalReady="v9";
