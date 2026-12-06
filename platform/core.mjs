// Public static demonstration only. All data are invented; no network, IAM or machine control.
export const roles=Object.freeze({
 it_admin:"Administrateur IT",biomedical_manager:"Responsable biomédical",clinical_staff:"Médecin (radiologue / gynécologue)",operator:"Manipulateur",midwife:"Sage-femme",biomedical_technician:"Technicien biomédical",finance:"Finance / direction",procurement:"Achats",supplier:"Fournisseur"
});
export const modules=Object.freeze({overview:"Vue d’ensemble",fleet:"Parc & équipements",signals:"Données multimodales",alerts:"Alertes & interventions",purchase:"Achats & budget",assistant:"Assistant documentaire",models:"Modèles IA & datasets",monitor:"Monitoring & LLMOps",cost:"FinOps & Green AI",admin:"Administration"});
const clinical=["clinical_staff","operator","midwife"],technical=[...clinical,"biomedical_technician","biomedical_manager"];
export const access={
 overview:Object.keys(roles),fleet:technical,signals:["biomedical_technician","biomedical_manager","it_admin"],
 alerts:technical,purchase:["biomedical_manager","finance","procurement","supplier"],
 assistant:technical,models:["biomedical_technician","biomedical_manager","it_admin"],
 monitor:["biomedical_manager","it_admin"],cost:["biomedical_manager","finance","procurement","it_admin"],admin:["it_admin"]
};
export const canView=(role,module)=>Object.hasOwn(roles,role)&&Object.hasOwn(access,module)&&(role==="it_admin"||access[module].includes(role));
export const devices=Object.freeze([
 {id:"SIM-001",family:"Respirateur",service:"Réanimation",critical:true,sequence:[24,30,34,41,52,61,73,82],modality:"série temporelle"},
 {id:"SIM-002",family:"Incubateur",service:"Néonatologie",critical:true,sequence:[20,23,25,24,28,30,34,31],modality:"série temporelle"},
 {id:"SIM-003",family:"Échographe",service:"Maternité",critical:false,sequence:[14,21,22,25,31,37,43,48],modality:"capture synthétique"},
 {id:"SIM-004",family:"IRM",service:"Radiologie",critical:false,sequence:[20,23,25,31,41,48,53,60],modality:"audio synthétique"},
 {id:"SIM-005",family:"Scanner",service:"Radiologie",critical:false,sequence:[20,21,24,23,null,null,null,null],modality:"journal texte"},
 {id:"SIM-006",family:"Pompe à perfusion",service:"Réanimation",critical:true,sequence:[19,22,31,35,43,58,75,88],modality:"série temporelle"},
 {id:"SIM-007",family:"Moniteur multiparamétrique",service:"Réanimation",critical:true,sequence:[22,25,28,26,29,30,31,32],modality:"journal texte"},
 {id:"SIM-008",family:"Équipement de laboratoire",service:"Laboratoire",critical:false,sequence:[23,26,29,33,40,44,55,59],modality:"capture synthétique"}
].map(d=>Object.freeze({...d,sequence:Object.freeze(d.sequence)})));
export const statusLabels={green:"Vert — normal selon fixture",orange:"Orange — à surveiller",red:"Rouge — critique simulé",gray:"Gris — données insuffisantes"};
export function status(value){
 if(typeof value!=="number"||!Number.isFinite(value)||value<0||value>100)return "gray";
 return value>=75?"red":value>=40?"orange":"green";
}
export function equipmentAt(step=7){
 const i=Number.isInteger(step)&&step>=0&&step<8?step:7;
 return devices.map(d=>({...d,value:d.sequence[i],status:status(d.sequence[i])}));
}
export const initialState=()=>({incident:"new",purchase:"technical_review",events:[]});
const edges={
 incident:{new:["report","reported",clinical],reported:["qualify","qualified",["biomedical_technician"]],qualified:["validate","technically_validated",["biomedical_manager"]],technically_validated:["record","recorded",["biomedical_technician"]]},
 purchase:{technical_review:["propose","technical_approved",["biomedical_manager"]],technical_approved:["financial_approve","financial_approved",["finance"]],financial_approved:["request_quote","requested",["procurement"]],requested:["submit","submitted",["supplier"]]}
};
export const actionLabels={report:"Signaler l’incident fictif",qualify:"Qualifier techniquement",validate:"Valider le dossier",record:"Enregistrer l’intervention fictive",propose:"Proposer le remplacement",financial_approve:"Valider le budget fictif",request_quote:"Demander un devis fictif",submit:"Soumettre le devis fictif"};
export const stateLabels={new:"Nouveau",reported:"Signalé",qualified:"Qualifié",technically_validated:"Validé techniquement",recorded:"Intervention consignée",technical_review:"Étude technique",technical_approved:"Proposition validée",financial_approved:"Budget validé (fictif)",requested:"Devis demandé",submitted:"Devis reçu (fictif)"};
export function nextAction(s,kind,role){
 const module=kind==="incident"?"alerts":kind==="purchase"?"purchase":null;
 if(!module||!canView(role,module))return null;
 const edge=edges[kind]?.[s[kind]];
 return edge?.[2].includes(role)?edge[0]:null;
}
export function advance(s,kind,role,action){
 if(!action||action!==nextAction(s,kind,role))throw Error("Transition non autorisée pour ce profil ou cet état.");
 const next=edges[kind][s[kind]][1];
 return {...s,[kind]:next,events:[...s.events,{id:"SIM-EVT-"+String(s.events.length+1).padStart(3,"0"),kind,role,action,before:s[kind],after:next,utc:new Date().toISOString()}]};
}
export const docs=Object.freeze([
 {id:"FIC-UI-01",title:"Données insuffisantes",body:"Dans ce scénario fictif, une mesure absente ou invalide est classée grise. La source et sa fraîcheur doivent être vérifiées. Aucune conclusion de normalité n’est possible."},
 {id:"FIC-UI-02",title:"Alerte critique",body:"Dans le parcours fictif, une alerte est transmise à un professionnel habilité pour qualification. Le chemin de signalement ne dépend pas du LLM. Ce prototype ne remplace aucune alarme médicale."},
 {id:"FIC-UI-03",title:"Remplacement et devis",body:"La proposition technique, la décision financière, la demande de devis et la réception sont quatre étapes distinctes. Le prototype n’effectue ni commande ni paiement."},
 {id:"FIC-UI-04",title:"Droits et sources",body:"Le corpus de démonstration est inventé. AI4I est un substitut industriel non médical, et aucune donnée patient ne doit être saisie. Les recommandations réelles nécessitent une source autorisée et une revue humaine."}
]);
export const questions=["Que signifie l’état gris ?","Comment traiter une alerte critique ?","Comment fonctionne le remplacement ?","Quelles données sont utilisées ?"];
export function reply(question,role){
 if(!canView(role,"assistant"))return {text:"Accès non disponible pour ce profil de démonstration.",sources:[]};
 const q=typeof question==="string"?question.trim().toLocaleLowerCase("fr"):"";
 const i=questions.findIndex(x=>x.toLocaleLowerCase("fr")===q);
 if(i<0)return {text:"Je ne peux pas répondre à cette demande : aucun passage autorisé du corpus fictif ne couvre cette question. Utilisez un scénario proposé et demandez une validation humaine.",sources:[]};
 return {text:docs[i].body,sources:[docs[i].id+" — "+docs[i].title]};
}
export const distribution=rows=>Object.fromEntries(["green","orange","red","gray"].map(k=>[k,rows.filter(r=>r.status===k).length]));
