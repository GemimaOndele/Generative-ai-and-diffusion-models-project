"use strict";
let token = "";
let generation = 0;
const el = id => document.getElementById(id);
const roleNames = {clinical_staff:"Médecin",operator:"Manipulateur",midwife:"Sage-femme",biomedical_technician:"Technicien biomédical",biomedical_manager:"Responsable biomédical",finance:"Finance",procurement:"Achats",supplier:"Fournisseur",it_admin:"Administrateur IT"};
const actions = {report:"Signaler",qualify:"Qualifier",validate:"Valider techniquement",record:"Enregistrer l'intervention",propose:"Approuver la proposition technique",financial_approve:"Valider le budget",request_quote:"Demander un devis",submit:"Soumettre le devis"};
async function request(path, data, session=token, method=null) {
  const options={headers:{Authorization:"Bearer "+session},cache:"no-store"};
  if(method)options.method=method;
  if(data){options.method="POST";options.headers["Content-Type"]="application/json";options.body=JSON.stringify(data);}
  const response=await fetch(path,options);
  if(!response.ok) throw new Error(response.status===401?"Session refusée":response.status===403?"Action non autorisée":"Requête impossible");
  return response.json();
}
function clearSession(){
  generation++;el("account-panel").hidden=true;el("account-list").replaceChildren();el("account-status").textContent="";el("session-metrics").textContent="";el("session-log").textContent="";token="";el("token").value="";el("identity").textContent="Non connecté";
  el("tasks").replaceChildren();el("status").textContent="";el("result").textContent="";el("quality").disabled=true;el("monitor").disabled=true;el("probe").disabled=true;el("metrics").replaceChildren();el("traces").textContent="";el("multimodal").disabled=true;el("lake-status").textContent="Gris — données non consultées";el("lake-metrics").replaceChildren();el("lake-proof").textContent="";el("sources").disabled=true;el("sources-table").replaceChildren();el("ai4i").disabled=true;el("ai4i-metrics").textContent="";el("ai4i-table").replaceChildren();el("ai4i-proof").textContent="";
}
async function refresh(g){
  const payload=await request("/api/tasks");
  if(g!==generation)return;
  const root=el("tasks");root.replaceChildren();
  if(!payload.tasks.length) root.textContent="Aucun dossier accessible pour ce rôle à cette étape.";
  for(const task of payload.tasks){
    const card=document.createElement("article");
    const title=document.createElement("h3");title.textContent=task.resource_id;card.append(title);
    const state=document.createElement("p");state.textContent=task.kind+" · "+task.state;card.append(state);
    for(const action of task.actions){
      const b=document.createElement("button");b.textContent=actions[action]||action;
      b.addEventListener("click",async()=>{
        if(g!==generation)return;
        b.disabled=true;
        try{
          const r=await request("/api/advance",{resource_id:task.resource_id,action});
          if(g!==generation)return;
          el("status").textContent="Action tracée : "+r.event.after+" / "+r.event.trace_id;
          await refresh(g);
        }catch(e){if(g===generation){el("status").textContent=e.message;b.disabled=false;}}
      });card.append(b);
    }root.append(card);
  }
}
el("login").addEventListener("click",async()=>{
  const candidate=el("token").value.trim(),old=token;clearSession();if(old)request("/api/session",null,old,"DELETE").catch(()=>{});const g=generation;
  try{
    const opened=await request("/api/session",null,candidate,"POST");
    if(g!==generation){await request("/api/session",null,opened.session_token,"DELETE").catch(()=>{});return;}
    token=opened.session_token;
    const me=await request("/api/me");
    if(g!==generation)return;
    el("identity").textContent=roleNames[me.role]||me.role;
    el("quality").disabled=!["biomedical_technician","biomedical_manager"].includes(me.role);
    el("monitor").disabled=!["it_admin","biomedical_manager"].includes(me.role);
    el("probe").disabled=el("monitor").disabled;
    el("multimodal").disabled=el("quality").disabled;
    el("sources").disabled=el("ai4i").disabled=![ "biomedical_technician","biomedical_manager","it_admin"].includes(me.role);
    el("account-panel").hidden=me.role!=="it_admin";
    if(me.role==="it_admin")await showAccounts(g);
    await refresh(g);
  }catch(e){if(g===generation){clearSession();el("status").textContent=e.message;}}
});
el("logout").addEventListener("click",()=>{const old=token;clearSession();if(old)request("/api/session",null,old,"DELETE").catch(()=>{});});
el("quality").addEventListener("click",async()=>{
  const g=generation;
  try{const r=await request("/api/quality");if(g===generation)el("result").textContent=JSON.stringify(r,null,2);}
  catch(e){if(g===generation)el("result").textContent=e.message;}
});

async function showMetrics(g){
  try{
    const r=await request("/api/monitoring");
    if(g!==generation)return;
    const root=el("metrics");root.replaceChildren();
    for(const [label,value] of [["Requêtes observées",r.n],["P50 API (ms)",r.p50_ms],["P95 API (ms)",r.p95_ms],["Erreurs serveur",r.server_errors],["Alerte readiness",r.readiness_alert_active?"ACTIVE":"Aucune"]]){
      const p=document.createElement("p");p.textContent=label+" : "+(value===null?"ND":value);root.append(p);
    }
    el("traces").textContent=JSON.stringify({alerts:r.alerts,recent_requests:r.recent_requests},null,2);
  }catch(e){if(g===generation)el("metrics").textContent=e.message;}
}
el("monitor").addEventListener("click",()=>showMetrics(generation));
el("probe").addEventListener("click",async()=>{
  const g=generation;
  try{await request("/readyz");}catch(e){/* failure is recorded server-side */}
  if(g===generation)await showMetrics(g);
});

el("multimodal").addEventListener("click",async()=>{
  const g=generation;
  el("lake-metrics").replaceChildren();el("lake-proof").textContent="";
  el("lake-status").textContent="Lecture en cours";
  try{
    const r=await request("/api/multimodal");
    if(g!==generation)return;
    const rows=[["Objets vérifiés",r.objects],["Série : points",r.modalities.series.samples],["Série : moyenne synthétique",r.modalities.series.mean],["Audio : fréquence (Hz)",r.modalities.audio.sample_rate_hz],["Audio : durée (s)",r.modalities.audio.duration_s],["Capture : dimensions",r.modalities.image.width_px+" × "+r.modalities.image.height_px],["Texte : lignes",r.modalities.text.lines]];
    for(const [label,value] of rows){
      const p=document.createElement("p");p.textContent=label+" : "+value;el("lake-metrics").append(p);
    }
    el("lake-proof").textContent=JSON.stringify({scope:r.scope,source_sha256:r.source_sha256,clinical_status:r.clinical_status,model_inference:r.model_inference},null,2);
    el("lake-status").textContent="Intégrité vérifiée — état machine gris (non évalué)";
  }catch(e){if(g===generation)el("lake-status").textContent="Gris — données indisponibles ou accès refusé";}
});

async function showAccounts(g){
  try{
    const [r,s]=await Promise.all([request("/api/accounts"),request("/api/sessions")]);if(g!==generation)return;
    el("session-metrics").textContent="Sessions actives : "+s.active_sessions+" · événements : "+s.events.length;
    el("session-log").textContent=JSON.stringify(s.events,null,2);
    const root=el("account-list");root.replaceChildren();
    for(const a of r.accounts){
      const row=document.createElement("article");
      const title=document.createElement("strong");title.textContent=roleNames[a.role]||a.role;
      const status=document.createElement("span");status.textContent=a.active?"Actif":"Suspendu";
      const b=document.createElement("button");b.textContent=a.active?"Suspendre":"Réactiver";b.disabled=a.protected;
      b.setAttribute("aria-label",b.textContent+" "+title.textContent);
      b.addEventListener("click",async()=>{
        if(g!==generation)return;b.disabled=true;
        try{await request("/api/accounts",{role:a.role,active:!a.active});if(g!==generation)return;el("account-status").textContent="Modification appliquée côté serveur.";await showAccounts(g);}
        catch(e){if(g===generation){el("account-status").textContent=e.message;b.disabled=false;}}
      });
      row.append(title,status,b);root.append(row);
    }
  }catch(e){if(g===generation){el("account-list").replaceChildren();el("account-status").textContent=e.message;}}
}
el("account-refresh").addEventListener("click",()=>showAccounts(generation));

el("ai4i").addEventListener("click",async()=>{
 const g=generation;el("ai4i-table").replaceChildren();el("ai4i-proof").textContent="";el("ai4i-metrics").textContent="Lecture vérifiée…";
 try{
  const r=await request("/api/ai4i");if(g!==generation)return;
  el("ai4i-metrics").textContent=r.rows.toLocaleString("fr-FR")+" observations · "+r.failure_labels+" labels de panne · proxy industriel non médical";
  const table=document.createElement("table"),head=document.createElement("tr"),keys=Object.keys(r.statistics);
  for(const name of ["Observation","Type",...keys]){const cell=document.createElement("th");cell.textContent=name;head.append(cell)}table.append(head);
  for(const row of r.samples){const tr=document.createElement("tr");for(const value of [row.record_id,row.type,...keys.map(k=>row.measurements[k])]){const td=document.createElement("td");td.textContent=value;tr.append(td)}table.append(tr)}
  el("ai4i-table").append(table);
  el("ai4i-proof").textContent=JSON.stringify({source:r.source,source_url:r.source_url,attribution:r.attribution,license:r.license,sha256:r.sha256,temporal:r.temporal,statistics:r.statistics},null,2);
 }catch(e){if(g===generation)el("ai4i-metrics").textContent="Gris — source approuvée indisponible ou accès refusé."}
});

el("sources").addEventListener("click",async()=>{
 const g=generation,root=el("sources-table");root.replaceChildren();
 try{const r=await request("/api/sources");if(g!==generation)return;
  for(const s of r.sources){const row=document.createElement("article");const h=document.createElement("h3");h.textContent=s.name+" · "+s.modality;const p=document.createElement("p");p.textContent=s.status+" — "+s.volume+" — "+s.rights;row.append(h,p);if(s.url){const a=document.createElement("a");a.href=s.url;a.target="_blank";a.rel="noopener noreferrer";a.textContent="Consulter la source";row.append(a)}root.append(row)}
 }catch(e){if(g===generation)root.textContent="Catalogue indisponible ou accès refusé."}
});
