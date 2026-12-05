"use strict";
let token = "";
let generation = 0;
const el = id => document.getElementById(id);
const roleNames = {clinical_staff:"Médecin",operator:"Manipulateur",midwife:"Sage-femme",biomedical_technician:"Technicien biomédical",biomedical_manager:"Responsable biomédical",finance:"Finance",procurement:"Achats",supplier:"Fournisseur",it_admin:"Administrateur IT"};
const actions = {report:"Signaler",qualify:"Qualifier",validate:"Valider techniquement",record:"Enregistrer l'intervention",propose:"Approuver la proposition technique",financial_approve:"Valider le budget",request_quote:"Demander un devis",submit:"Soumettre le devis"};
async function request(path, data, session=token) {
  const options={headers:{Authorization:"Bearer "+session},cache:"no-store"};
  if(data){options.method="POST";options.headers["Content-Type"]="application/json";options.body=JSON.stringify(data);}
  const response=await fetch(path,options);
  if(!response.ok) throw new Error(response.status===401?"Session refusée":response.status===403?"Action non autorisée":"Requête impossible");
  return response.json();
}
function clearSession(){
  generation++;token="";el("token").value="";el("identity").textContent="Non connecté";
  el("tasks").replaceChildren();el("status").textContent="";el("result").textContent="";el("quality").disabled=true;el("monitor").disabled=true;el("probe").disabled=true;el("metrics").replaceChildren();el("traces").textContent="";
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
  const candidate=el("token").value.trim();clearSession();token=candidate;const g=generation;
  try{
    const me=await request("/api/me");
    if(g!==generation)return;
    el("identity").textContent=roleNames[me.role]||me.role;
    el("quality").disabled=!["biomedical_technician","biomedical_manager"].includes(me.role);
    el("monitor").disabled=!["it_admin","biomedical_manager"].includes(me.role);
    el("probe").disabled=el("monitor").disabled;
    await refresh(g);
  }catch(e){if(g===generation){clearSession();el("status").textContent=e.message;}}
});
el("logout").addEventListener("click",clearSession);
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
