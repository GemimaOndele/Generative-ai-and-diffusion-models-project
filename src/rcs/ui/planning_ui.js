/* Planification de maintenance — semaine / jour / mois / liste.
   Synthetic weekly plan + traced human decisions. Every right is checked server-side;
   this view only shows what /api/planning returns. No automatic equipment action. */
(function(){
"use strict";
const lang=()=>window.RCSLocale?.language==="en-US"?"en-US":"fr-FR";
const t=(fr,en)=>lang()==="en-US"?en:fr;
const E=(tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n;};
const KIND={controle:["Contrôle","Inspection"],preventif:["Préventif","Preventive"],predictif:["Prédictif","Predictive"],correctif:["Correctif","Corrective"],stock:["Stock","Stock"],absence:["Indisponibilité","Unavailable"]};
const WORK=["controle","preventif","predictif","correctif","stock"];
const ORIGIN={synthetic_plan:["Démo fictive","Fictional demo"],human:["Enregistrée","Recorded"],ai_accepted:["Proposition IA validée","AI proposal approved"],ai_proposal:["Proposition IA à valider","AI proposal to review"]};
const ALERT={overdue:["En retard (non clôturée)","Overdue (not closed)"],late_start:["Non démarrée à l’heure","Not started on time"],reminder:["Rappel : dans moins de 24 h","Reminder: within 24 h"]};
const RULE={status_red:["alerte rouge du rejeu","red replay alert"],status_gray:["signal absent","missing signal"],status_orange:["vigilance orange du rejeu","orange replay warning"],forecast_red:["prévision rouge","red forecast"],forecast_orange:["prévision orange","orange forecast"]};
const STATE={planned:["Planifié","Planned"],in_progress:["En cours","In progress"],done:["Terminé","Done"],cancelled:["Annulé","Cancelled"]};
const ACTION={absence:["Indisponibilité déclarée","Unavailability declared"],create:["Création","Created"],reschedule:["Déplacement","Rescheduled"],assign:["Assignation","Assigned"],start:["Démarrage","Started"],complete:["Clôture","Completed"],cancel:["Annulation","Cancelled"]};
const ROLE={biomedical_manager:["Responsable biomédical","Biomedical manager"],biomedical_technician:["Technicien biomédical","Biomedical technician"],it_admin:["Administrateur IT","IT administrator"]};
const FAMILY={"Respirateur":"Ventilator","Incubateur":"Incubator","Échographe":"Ultrasound","IRM":"MRI","Scanner":"CT scanner","Pompe à perfusion":"Infusion pump","Moniteur multiparamétrique":"Multiparameter monitor","Équipement de laboratoire":"Laboratory equipment"};
const pick=(map,key)=>{const v=map[key];return v?t(v[0],v[1]):key;};
const DURATIONS=[15,30,45,60,90,120,180,240,360,480];
const DAY0=7*60,DAY1=20*60;
// Calendar arithmetic on wall-clock dates (no time-zone conversion).
const parse=d=>{const [y,m,day]=d.split("-").map(Number);return new Date(Date.UTC(y,m-1,day));};
const iso=dt=>dt.toISOString().slice(0,10);
const addDays=(d,n)=>{const x=parse(d);x.setUTCDate(x.getUTCDate()+n);return iso(x);};
const monday=d=>{const x=parse(d);return addDays(d,-((x.getUTCDay()+6)%7));};
const minutesOf=s=>Number(s.slice(11,13))*60+Number(s.slice(14,16));
const hhmm=m=>String(Math.floor(m/60)).padStart(2,"0")+":"+String(m%60).padStart(2,"0");
const dayLabel=(d,opts)=>new Intl.DateTimeFormat(lang(),Object.assign({timeZone:"UTC"},opts)).format(parse(d));
const localToday=()=>{const p=Object.fromEntries(new Intl.DateTimeFormat("en-CA",{timeZone:"Europe/Paris",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date()).map(x=>[x.type,x.value]));return p.year+"-"+p.month+"-"+p.day;};

window.mountRoboCarePlanning=function(root,opts){
 const request=opts.request;
 const mobile=window.matchMedia?.("(max-width: 700px)");
 const st={view:mobile?.matches?"list":"week",anchor:localToday(),data:null,kinds:new Set(Object.keys(KIND)),ai:true,tech:"all",equipment:"all",selected:null,seq:0,disposed:false};
 root.replaceChildren();root.classList.add("planning");
 const toolbar=E("div",null,"planning-toolbar"),nav=E("div",null,"planning-nav");
 const prev=E("button","‹","secondary"),todayBtn=E("button",null,"secondary"),next=E("button","›","secondary");
 for(const b of [prev,todayBtn,next])b.type="button";
 const period=E("h4",null,"planning-period");period.setAttribute("aria-live","polite");
 nav.append(prev,todayBtn,next,period);
 const views=E("div",null,"planning-views");views.setAttribute("role","group");
 const viewButtons={};
 for(const v of ["day","week","month","list"]){const b=E("button",null,"secondary");b.type="button";b.dataset.view=v;b.addEventListener("click",()=>{st.view=v;load();});viewButtons[v]=b;views.append(b);}
 const createBtn=E("button");createBtn.type="button";createBtn.hidden=true;
 toolbar.append(nav,views,createBtn);
 const filters=E("div",null,"planning-filters"),legend=E("div",null,"planning-legend");legend.setAttribute("role","group");
 const techLabel=E("label"),techSelect=E("select");techSelect.id="planning-tech";techLabel.htmlFor=techSelect.id;
 const eqLabel=E("label"),eqSelect=E("select");eqSelect.id="planning-equipment";eqLabel.htmlFor=eqSelect.id;
 const techBox=E("span",null,"planning-filter"),eqBox=E("span",null,"planning-filter");techBox.append(techLabel,techSelect);eqBox.append(eqLabel,eqSelect);
 filters.append(legend,techBox,eqBox);
 const status=E("p",null,"planning-status");status.setAttribute("role","status");status.setAttribute("aria-live","polite");
 const body=E("div",null,"planning-body"),key=E("p",null,"planning-key"),insight=E("div",null,"planning-insight");
 const detail=E("section",null,"planning-detail");detail.hidden=true;detail.tabIndex=-1;
 const form=E("section",null,"planning-create");form.hidden=true;form.tabIndex=-1;
 const note=E("p",null,"muted planning-note");
 root.append(toolbar,filters,key,status,insight,body,detail,form,note);

 prev.addEventListener("click",()=>{st.anchor=step(-1);load();});
 next.addEventListener("click",()=>{st.anchor=step(1);load();});
 todayBtn.addEventListener("click",()=>{st.anchor=st.data?.today||localToday();load();});
 techSelect.addEventListener("change",()=>{st.tech=techSelect.value;renderBody();});
 eqSelect.addEventListener("change",()=>{st.equipment=eqSelect.value;renderBody();});
 createBtn.addEventListener("click",()=>openCreate());

 function step(dir){
  if(st.view==="day")return addDays(st.anchor,dir);
  if(st.view==="month"){const d=parse(st.anchor);d.setUTCDate(1);d.setUTCMonth(d.getUTCMonth()+dir);return iso(d);}
  return addDays(st.anchor,7*dir);
 }
 function range(){
  if(st.view==="day")return [st.anchor,1];
  if(st.view==="month"){const first=st.anchor.slice(0,8)+"01";return [monday(first),42];}
  return [monday(st.anchor),7];
 }
 async function load(keep){
  const seq=++st.seq,[start,days]=range();
  if(!keep){detail.hidden=true;st.selected=null;}
  status.textContent=t("Chargement du planning…","Loading the schedule…");
  syncChrome();
  try{
   const data=await request("/api/planning/"+start+"/"+days);
   if(seq!==st.seq||st.disposed)return;
   st.data=data;status.textContent="";
  }catch(e){
   if(seq!==st.seq||st.disposed)return;
   st.data=null;body.replaceChildren();
   status.textContent=e.code==="planning_unavailable"?t("Planification indisponible : la table persistante n’est pas encore installée sur cette base (migration v10). Aucune donnée n’a été modifiée.","Scheduling unavailable: the persistent table is not installed on this database yet (migration v10). No data was changed."):e.message;
   return;
  }
  syncChrome();renderFilters();renderBody();renderInsight();
  if(keep&&st.selected){const s=st.data.slots.find(x=>x.id===st.selected);if(s)openDetail(s,false);else detail.hidden=true;}
 }
 function syncChrome(){
  todayBtn.textContent=t("Aujourd’hui","Today");prev.setAttribute("aria-label",t("Période précédente","Previous period"));next.setAttribute("aria-label",t("Période suivante","Next period"));
  views.setAttribute("aria-label",t("Affichage du planning","Schedule view"));
  for(const [v,b] of Object.entries(viewButtons)){b.textContent=t({day:"Jour",week:"Semaine",month:"Mois",list:"Liste"}[v],{day:"Day",week:"Week",month:"Month",list:"List"}[v]);b.setAttribute("aria-pressed",String(st.view===v));}
  createBtn.textContent=t("+ Nouveau créneau","+ New slot");createBtn.hidden=!st.data?.can_create;
  const [start,days]=range();
  period.textContent=st.view==="day"?dayLabel(start,{weekday:"long",day:"numeric",month:"long",year:"numeric"}):
   st.view==="month"?dayLabel(st.anchor.slice(0,8)+"01",{month:"long",year:"numeric"}):
   t("Semaine du ","Week of ")+dayLabel(start,{day:"numeric",month:"long"})+" "+t("au","to")+" "+dayLabel(addDays(start,days-1),{day:"numeric",month:"long",year:"numeric"});
  legend.setAttribute("aria-label",t("Types d’intervention affichés","Intervention types shown"));
  key.textContent=t("Lecture : motif hachuré = démo fictive · bordure pleine = intervention enregistrée · pointillés = proposition IA à valider · gris hachuré = indisponibilité.","Key: hatched = fictional demo · solid border = recorded intervention · dashed = AI proposal to review · grey hatched = unavailability.");
  note.textContent=t("Exemple fictif : plan hebdomadaire synthétique et décisions humaines tracées. Heures locales (Europe/Paris). Aucune commande automatique d’équipement : le planning organise le travail humain.","Fictional example: synthetic weekly plan and traced human decisions. Local times (Europe/Paris). No automatic equipment command: the schedule organises human work.");
 }
 function renderFilters(){
  const d=st.data;legend.replaceChildren();
  for(const k of Object.keys(KIND)){
   const n=d.slots.filter(s=>s.kind===k).length;if(k==="absence"&&!n)continue;
   const b=E("button",null,"planning-chip kind-"+k);b.type="button";
   const dot=E("span",null,"planning-dot");dot.setAttribute("aria-hidden","true");
   b.append(dot,document.createTextNode(pick(KIND,k)+" · "+n));b.setAttribute("aria-pressed",String(st.kinds.has(k)));
   b.addEventListener("click",()=>{if(st.kinds.has(k))st.kinds.delete(k);else st.kinds.add(k);renderFilters();renderBody();});
   legend.append(b);
  }
  if((d.proposals||[]).length){const b=E("button",null,"planning-chip origin-ai_proposal");b.type="button";
   const dot=E("span",null,"planning-dot");dot.setAttribute("aria-hidden","true");
   b.append(dot,document.createTextNode(t("Propositions IA","AI proposals")+" · "+d.proposals.length));b.setAttribute("aria-pressed",String(st.ai));
   b.addEventListener("click",()=>{st.ai=!st.ai;renderFilters();renderBody();});legend.append(b);}
  techLabel.textContent=t("Technicien","Technician");techSelect.replaceChildren();
  const opt=(v,l)=>{const o=E("option",l);o.value=v;return o;};
  techSelect.append(opt("all",t("Tous","All")),opt("none",t("Non assignés","Unassigned")));
  if(d.slots.some(s=>s.technician?.is_me))techSelect.append(opt("mine",t("Mes interventions","My interventions")));
  const names=new Map();for(const x of d.technicians||[])names.set(x.id,x.name);
  for(const [id,name] of names)techSelect.append(opt(id,name));
  if(![...techSelect.options].some(o=>o.value===st.tech))st.tech="all";techSelect.value=st.tech;
  techBox.hidden=!d.slots.some(s=>s.technician?.id)&&!names.size;
  eqLabel.textContent=t("Équipement","Equipment");eqSelect.replaceChildren(opt("all",t("Tous les équipements","All equipment")));
  for(const q of d.equipment)eqSelect.append(opt(q.id,q.id+" · "+family(q.family)));
  if(![...eqSelect.options].some(o=>o.value===st.equipment))st.equipment="all";eqSelect.value=st.equipment;
 }
 const family=f=>lang()==="en-US"?(FAMILY[f]||f):f;
 function shown(){
  return st.data.slots.filter(s=>st.kinds.has(s.kind)&&(st.equipment==="all"||s.equipment_id===st.equipment)&&
   (st.tech==="all"||(st.tech==="none"?!s.technician:st.tech==="mine"?s.technician?.is_me:s.technician?.id===st.tech)))
   .concat(st.ai?ghosts():[]).sort((a,b)=>a.start.localeCompare(b.start));
 }
 // AI proposals drawn in the calendar as dashed, not-yet-real slots.
 function ghosts(){
  const [start,days]=range(),end=addDays(start,days);
  return (st.data.proposals||[]).filter(p=>p.start&&p.start.slice(0,10)>=start&&p.start.slice(0,10)<end&&
   (st.equipment==="all"||p.equipment_id===st.equipment)&&st.kinds.has(p.kind)&&
   (st.tech==="all"||(st.tech==="none"?!p.technician:st.tech==="mine"?p.technician?.is_me:p.technician?.id===st.tech)))
   .map(p=>Object.assign({},p,{state:"planned",actions:[],ghost:true}));
 }
 function techName(s){return s.technician?s.technician.name+(s.technician.is_me?" ("+t("vous","you")+")":""):t("Non assigné","Not assigned");}
 function equipmentName(s){return s.equipment?s.equipment.id+" · "+family(s.equipment.family):t("Atelier biomédical","Biomedical workshop");}
 function timeRange(s){const m=minutesOf(s.start);return hhmm(m)+"–"+hhmm(m+s.minutes);}
 function slotButton(s,compact,month){
  const b=E("button",null,"planning-slot kind-"+s.kind+" state-"+s.state+" origin-"+s.origin);b.type="button";b.dataset.slot=s.id;
  const time=E("span",month?s.start.slice(11):timeRange(s),"planning-slot-time"),title=E("strong",s.title);
  b.append(time,E("span",", ","planning-sr"),title,E("span",", "+pick(ORIGIN,s.origin)+", "+pick(KIND,s.kind)+(compact?", "+(month?s.minutes+" min, ":"")+equipmentName(s)+", "+techName(s):"")+(s.state==="planned"?", "+pick(STATE,s.state):""),"planning-sr"));
  if(!compact){b.append(E("span",equipmentName(s),"planning-slot-meta"),E("span",techName(s),"planning-slot-meta"+(s.technician?"":" unassigned")));}
  if(s.state!=="planned")b.append(E("span",pick(STATE,s.state),"planning-badge"));
  if(s.origin==="ai_proposal"||s.origin==="ai_accepted")b.append(E("span",s.origin==="ai_proposal"?t("IA · à valider","AI · to review"):t("IA · validée","AI · approved"),"planning-badge planning-ai-badge"));
  b.addEventListener("click",()=>s.ghost?openProposal(s.id):openDetail(s,true));
  return b;
 }
 function renderBody(){
  if(!st.data)return;
  const list=shown();body.replaceChildren();
  if(st.view==="list")return renderList(list);
  if(st.view==="month")return renderMonth(list);
  renderGrid(list);
 }
 function renderGrid(list){
  const [start,days]=range();let cols=[];
  for(let i=0;i<days;i++){const d=addDays(start,i),wd=(parse(d).getUTCDay()+6)%7;if(days===1||wd<5||list.some(s=>s.start.startsWith(d)))cols.push(d);}
  const wrap=E("div",null,"planning-scroll"),grid=E("div",null,"planning-grid");
  wrap.setAttribute("role","region");wrap.setAttribute("aria-label",period.textContent);wrap.tabIndex=0;
  grid.style.gridTemplateColumns="3.5rem repeat("+cols.length+",minmax("+(cols.length>1?"7.5rem":"12rem")+",1fr))";
  grid.style.gridTemplateRows="auto repeat("+((DAY1-DAY0)/15)+",1.35rem)";
  grid.append(E("span",null,"planning-corner"));
  cols.forEach((d,i)=>{const h=E("div",null,"planning-day-head"+(d===st.data.today?" today":""));h.style.gridColumn=String(i+2);
   h.append(E("span",dayLabel(d,{weekday:"short"})),E("strong",dayLabel(d,{day:"numeric",month:"short"})));grid.append(h);});
  for(let m=DAY0;m<DAY1;m+=60){const l=E("span",hhmm(m),"planning-hour");l.style.gridRow=(2+(m-DAY0)/15)+" / span 4";l.style.gridColumn="1";grid.append(l);
   const line=E("span",null,"planning-line");line.style.gridRow=String(2+(m-DAY0)/15);line.style.gridColumn="2 / -1";grid.append(line);}
  cols.forEach((d,i)=>{
   const day=list.filter(s=>s.start.startsWith(d)),lanes=[];
   for(const s of day){const a=minutesOf(s.start);let lane=lanes.findIndex(end=>end<=a);if(lane<0){lane=lanes.length;lanes.push(0);}lanes[lane]=a+s.minutes;s._lane=lane;}
   for(const s of day){
    const a=Math.max(DAY0,minutesOf(s.start)),span=Math.max(1,Math.min(s.minutes,DAY1-a)/15),b=slotButton(s,span<=4);
    b.style.gridColumn=String(i+2);b.style.gridRow=(2+(a-DAY0)/15)+" / span "+span;
    if(lanes.length>1){b.style.width=(100/lanes.length)+"%";b.style.marginLeft=(s._lane*100/lanes.length)+"%";}
    grid.append(b);
   }
  });
  wrap.append(grid);body.append(wrap);
  if(!list.length)body.append(E("p",t("Aucune intervention ne correspond aux filtres sur cette période.","No intervention matches the filters in this period."),"muted"));
 }
 function renderMonth(list){
  const [start]=range(),month=st.anchor.slice(0,7),grid=E("div",null,"planning-month");
  grid.setAttribute("role","region");grid.setAttribute("aria-label",period.textContent);
  for(let i=0;i<7;i++)grid.append(E("span",dayLabel(addDays(start,i),{weekday:"short"}),"planning-month-head"));
  for(let i=0;i<42;i++){
   const d=addDays(start,i),cell=E("div",null,"planning-month-day"+(d.startsWith(month)?"":" outside")+(d===st.data.today?" today":""));
   const open=E("button",dayLabel(d,{day:"numeric"}),"planning-month-date");open.type="button";
   open.setAttribute("aria-label",t("Ouvrir le ","Open ")+dayLabel(d,{weekday:"long",day:"numeric",month:"long"}));
   open.addEventListener("click",()=>{st.view="day";st.anchor=d;load();});cell.append(open);
   const day=list.filter(s=>s.start.startsWith(d));
   for(const s of day.slice(0,3))cell.append(slotButton(s,true,true));
   if(day.length>3){const more=E("button","+"+(day.length-3)+" "+t("autres","more"),"planning-more");more.type="button";more.addEventListener("click",()=>{st.view="day";st.anchor=d;load();});cell.append(more);}
   grid.append(cell);
  }
  body.append(grid);
 }
 function renderList(list){
  if(!list.length){body.append(E("p",t("Aucune intervention ne correspond aux filtres sur cette période.","No intervention matches the filters in this period."),"muted"));return;}
  const wrap=E("div",null,"tablewrap"),table=E("table",null,"planning-table"),head=E("tr");
  table.append(E("caption",period.textContent));
  for(const h of [t("Date","Date"),t("Horaire","Time"),t("Type","Type"),t("Intervention","Intervention"),t("Équipement","Equipment"),t("Technicien","Technician"),t("État","State"),t("Origine","Origin")]){const th=E("th",h);th.scope="col";head.append(th);}
  const thead=E("thead"),tbody=E("tbody");thead.append(head);
  for(const s of list){
   const tr=E("tr",null,"state-"+s.state+" origin-"+s.origin),open=E("button",s.title,"link-button");open.type="button";open.addEventListener("click",()=>s.ghost?openProposal(s.id):openDetail(s,true));
   const kind=E("td"),chip=E("span",pick(KIND,s.kind),"planning-tag kind-"+s.kind);kind.append(chip);
   const title=E("td");title.append(open);
   tr.append(E("td",dayLabel(s.start.slice(0,10),{weekday:"short",day:"numeric",month:"short"})),E("td",timeRange(s)),kind,title,E("td",equipmentName(s)),E("td",techName(s)),E("td",s.ghost?"—":pick(STATE,s.state)),E("td",pick(ORIGIN,s.origin)));
   tbody.append(tr);
  }
  wrap.tabIndex=0;wrap.setAttribute("role","region");wrap.setAttribute("aria-label",period.textContent);
  table.append(thead,tbody);wrap.append(table);body.append(wrap);
 }

 // --- Insight: alerts, AI proposals, availability ----------------------------
 function basisText(b){
  const parts=[pick(RULE,b.rule)];
  if(b.value!=null)parts.push(t("index ","index ")+b.value);
  if(b.forecast_index!=null)parts.push(t("prévision ","forecast ")+b.forecast_index+t(" à +2 points"," at +2 points"));
  return parts.join(" · ")+". "+t("Rejeu synthétique et règle de démonstration : pas une probabilité clinique de panne.","Synthetic replay and demonstration rule: not a clinical failure probability.");
 }
 function partText(p){
  if(p.quantity==null)return p.sku;
  return p.sku+" "+(p.label||"")+" · "+t("stock ","stock ")+p.quantity+"/"+p.minimum+(p.quantity<1?" · "+t("rupture","out of stock"):p.below_minimum?" · "+t("sous le seuil","below minimum"):"");
 }
 function whenText(start){return dayLabel(start.slice(0,10),{weekday:"short",day:"numeric",month:"short"})+" "+start.slice(11);}
 function goTo(id,start){
  const s=st.data.slots.find(x=>x.id===id);
  if(s){openDetail(s,true);return;}
  st.view="day";st.anchor=start.slice(0,10);st.selected=id;load(true);
 }
 function renderInsight(){
  insight.replaceChildren();const d=st.data;if(!d)return;
  const alerts=d.alerts||[],props=d.proposals||[],covered=d.covered||[],avail=d.availability||[];
  if(alerts.length){
   const box=E("section",null,"planning-card planning-alerts"),h=E("h5",t("À surveiller","To watch")+" ("+alerts.length+")"),ul=E("ul");
   box.setAttribute("aria-label",t("Rappels et retards","Reminders and delays"));
   for(const a of alerts){
    const li=E("li",null,"alert-"+a.type),b=E("button",null,"planning-link");b.type="button";
    b.append(E("strong",pick(ALERT,a.type)),document.createTextNode(" · "+whenText(a.start)+" · "+a.title+(a.equipment_id?" · "+a.equipment_id:"")+(a.technician?" · "+a.technician:"")));
    b.addEventListener("click",()=>goTo(a.slot_id,a.start));li.append(b);ul.append(li);
   }
   box.append(h,ul);insight.append(box);
  }
  if(props.length||covered.length){
   const box=E("section",null,"planning-card planning-proposals");
   box.append(E("h5",t("Propositions RoboCare AI à valider","RoboCare AI proposals to review")+" ("+props.length+")"),
    E("p",t("Calculées à partir des alertes et prévisions du rejeu synthétique. Rien n’est planifié tant qu’un responsable biomédical n’a pas validé.","Computed from the alerts and forecasts of the synthetic replay. Nothing is scheduled until a biomedical manager approves."),"muted"));
   const ul=E("ul");
   for(const p of props){
    const li=E("li",null,"planning-proposal kind-"+p.kind),b=E("button",null,"planning-link");b.type="button";b.dataset.proposal=p.id;
    b.append(E("span",pick(KIND,p.kind),"planning-tag kind-"+p.kind),document.createTextNode(" "+p.equipment_id+" · "+(p.start?whenText(p.start):t("aucun créneau libre","no free slot"))+" · "+pick(RULE,p.basis.rule)));
    b.addEventListener("click",()=>openProposal(p.id));li.append(b);ul.append(li);
   }
   for(const c of covered){
    const li=E("li",null,"muted");
    li.textContent=c.equipment_id+" · "+(c.reason==="already_planned"?t("signal déjà couvert par le planning","signal already covered by the schedule"):c.reason==="accepted"?t("proposition validée cette semaine","proposal approved this week"):t("proposition écartée cette semaine","proposal dismissed this week"));
    if(c.slot_id){const b=E("button",t("voir le créneau","view slot"),"planning-link");b.type="button";b.addEventListener("click",()=>{const s=st.data.slots.find(x=>x.id===c.slot_id);if(s)openDetail(s,true);else status.textContent=t("Créneau hors de la période affichée.","Slot outside the displayed period.");});li.append(document.createTextNode(" · "),b);}
    ul.append(li);
   }
   box.append(ul);insight.append(box);
  }
  if(avail.length||d.can_declare_absence){
   const box=E("section",null,"planning-card planning-availability");
   box.append(E("h5",t("Disponibilités des techniciens","Technician availability")));
   if(avail.length){
    const table=E("table",null,"planning-table"),thead=E("thead"),tr=E("tr"),tbody=E("tbody");
    table.append(E("caption",t("Charge sur la période affichée (jours ouvrés, 07:00–20:00)","Load over the displayed period (working days, 07:00–20:00)")));
    for(const h of [t("Technicien","Technician"),t("Planifié","Booked"),t("Indisponible","Unavailable"),t("Capacité","Capacity")]){const th=E("th",h);th.scope="col";tr.append(th);}
    thead.append(tr);
    const hours=m=>(m/60).toLocaleString(lang(),{maximumFractionDigits:1})+" h";
    for(const a of avail){const row=E("tr");row.append(E("td",a.name),E("td",hours(a.booked_minutes)),E("td",hours(a.absent_minutes)),E("td",hours(a.capacity_minutes)));tbody.append(row);}
    table.append(thead,tbody);const wrap=E("div",null,"tablewrap");wrap.tabIndex=0;wrap.setAttribute("role","region");wrap.setAttribute("aria-label",t("Charge des techniciens","Technician load"));wrap.append(table);box.append(wrap);
   }
   if(d.can_declare_absence){
    const fs=E("fieldset"),date=E("input"),tm=select(timeOptions(),"14:00"),dur=select(durationOptions(),"120");date.type="date";date.value=d.today;
    const techs=d.technicians||[],who=techs.length?select(techs.map(x=>[x.id,x.name]),techs[0].id):null;
    const go=E("button",t("Déclarer…","Declare…"),"secondary");go.type="button";
    fs.append(E("legend",techs.length?t("Déclarer une indisponibilité","Declare an unavailability"):t("Déclarer mon indisponibilité","Declare my unavailability")));
    if(who)fs.append(field(t("Technicien","Technician"),who));
    fs.append(field(t("Jour","Day"),date),field(t("Heure","Time"),tm),field(t("Durée","Duration"),dur),go);
    go.addEventListener("click",()=>{if(!date.value)return date.focus();const payload={action:"absence",start:date.value+"T"+tm.value,minutes:Number(dur.value)};if(who)payload.technician=who.value;
     confirmStep(fs,t("Déclarer une indisponibilité le ","Declare an unavailability on ")+dayLabel(date.value,{weekday:"long",day:"numeric",month:"long"})+" "+tm.value+" ("+payload.minutes+" min) ?",()=>decide(payload,fs,t("Indisponibilité enregistrée.","Unavailability saved.")));});
    box.append(fs);
   }
   insight.append(box);
  }
 }
 function openProposal(id){
  const p=(st.data.proposals||[]).find(x=>x.id===id);if(!p)return;
  st.selected=null;form.hidden=true;detail.replaceChildren();detail.hidden=false;
  const head=E("div",null,"module-heading"),close=E("button",t("Fermer","Close"),"secondary");close.type="button";
  close.addEventListener("click",()=>{detail.hidden=true;insight.querySelector('[data-proposal="'+id+'"]')?.focus();});
  head.append(E("h4",p.title+" · "+p.equipment_id),close);detail.setAttribute("aria-label",p.title);
  const dl=E("dl",null,"planning-facts"),fact=(k,v)=>{dl.append(E("dt",k),E("dd",v));};
  fact(t("Origine","Origin"),t("Proposition RoboCare AI, non planifiée tant qu’elle n’est pas validée","RoboCare AI proposal, not scheduled until approved"));
  fact(t("Type","Type"),pick(KIND,p.kind));fact(t("Équipement","Equipment"),equipmentName(p)+(p.equipment?" · "+p.equipment.service:""));
  fact(t("Créneau proposé","Proposed slot"),p.start?dayLabel(p.start.slice(0,10),{weekday:"long",day:"numeric",month:"long"})+" · "+timeRange(p):t("Aucun créneau libre dans l’horizon : choisissez-en un","No free slot within the horizon: choose one"));
  fact(t("Technicien proposé","Proposed technician"),techName(p));fact(t("Fondement","Basis"),basisText(p.basis));
  fact(t("Pièces de rechange","Spare parts"),p.parts.length?p.parts.map(partText).join(" ; "):t("Aucune pièce associée dans le stock fictif","No associated part in the fictional stock"));
  detail.append(head,dl);
  const acts=E("div",null,"planning-actions");
  if(p.can_decide){
   const box=E("fieldset"),date=E("input"),tm=select(timeOptions(),p.start?p.start.slice(11):"09:00");date.type="date";date.required=true;date.value=p.start?p.start.slice(0,10):"";
   const who=select([["",t("Non assigné","Not assigned")],...(st.data.technicians||[]).map(x=>[x.id,x.name])],p.technician?.id||"");
   const dossier=select([["",t("Aucun dossier","No file")],...(st.data.dossiers||[]).map(x=>[x.id,x.id+" · "+x.kind+" · "+x.state])],"");
   const go=E("button",t("Valider et planifier…","Approve and schedule…"));go.type="button";go.disabled=!date.value;date.addEventListener("change",()=>{go.disabled=!date.value;});
   box.append(E("legend",t("Validation humaine","Human approval")),field(t("Jour","Day"),date),field(t("Heure","Time"),tm),field(t("Technicien","Technician"),who),field(t("Dossier d’intervention lié","Linked intervention file"),dossier),go);
   go.addEventListener("click",()=>{if(!date.value)return date.focus();const payload={action:"accept_proposal",proposal_id:p.id,start:date.value+"T"+tm.value,technician:who.value||null};if(dossier.value)payload.dossier_id=dossier.value;
    confirmStep(box,t("Planifier cette proposition le ","Schedule this proposal on ")+dayLabel(date.value,{weekday:"long",day:"numeric",month:"long"})+" "+tm.value+" ? "+t("La décision et son fondement sont tracés.","The decision and its basis are traced."),()=>decide(payload,box,t("Proposition validée et planifiée.","Proposal approved and scheduled.")));});
   const no=E("fieldset"),reason=E("input");reason.maxLength=200;reason.minLength=3;
   const drop=E("button",t("Écarter…","Dismiss…"),"secondary");drop.type="button";
   no.append(E("legend",t("Écarter la proposition","Dismiss the proposal")),field(t("Motif (3 à 200 caractères)","Reason (3 to 200 characters)"),reason),drop);
   drop.addEventListener("click",()=>{if(reason.value.trim().length<3){reason.focus();return;}
    confirmStep(no,t("Écarter cette proposition pour la semaine ? Le motif est tracé.","Dismiss this proposal for the week? The reason is traced."),()=>decide({action:"dismiss_proposal",proposal_id:p.id,reason:reason.value.trim()},no,t("Proposition écartée.","Proposal dismissed.")));});
   acts.append(box,no);
  }else acts.append(E("p",t("Seul le responsable biomédical peut valider ou écarter une proposition.","Only the biomedical manager can approve or dismiss a proposal."),"muted"));
  detail.append(acts);detail.focus();detail.scrollIntoView({block:"nearest"});
 }
 // --- Detail and human decisions (two-step confirmation) ---------------------
 function field(labelText,control){const l=E("label",null,"planning-field"),s=E("span",labelText);l.append(s,control);return l;}
 function select(values,current){const s=E("select");for(const [v,l] of values){const o=E("option",l);o.value=v;s.append(o);}if(current!=null)s.value=current;return s;}
 const timeOptions=()=>{const out=[];for(let m=DAY0;m<DAY1;m+=15)out.push([hhmm(m),hhmm(m)]);return out;};
 const durationOptions=()=>DURATIONS.map(m=>[String(m),m<60?m+" min":(m/60).toLocaleString(lang())+" h"]);
 function confirmStep(box,summary,run){
  box.querySelector(".planning-confirm")?.remove();
  const c=E("div",null,"planning-confirm"),p=E("p",summary),ok=E("button",t("Confirmer","Confirm")),no=E("button",t("Annuler","Cancel"),"secondary");
  ok.type=no.type="button";c.setAttribute("role","group");c.setAttribute("aria-label",t("Confirmation","Confirmation"));
  no.addEventListener("click",()=>c.remove());
  ok.addEventListener("click",async()=>{ok.disabled=no.disabled=true;try{await run();}finally{ok.disabled=no.disabled=false;}});
  c.append(p,ok,no);box.append(c);ok.focus();
 }
 function explain(e){
  if(e.code==="stale_state")return t("Ce créneau a été modifié par quelqu’un d’autre. Rien n’a été enregistré : la vue est actualisée.","This slot was changed by someone else. Nothing was saved: the view has been refreshed.");
  if(e.code==="planning_conflict"){
   const items=(e.payload?.conflicts||[]).map(c=>{const o=st.data?.slots.find(x=>x.id===c.slot_id);return (o?o.title:t("un autre créneau","another slot"))+" ("+c.start.slice(11)+", "+(c.reason==="technician"?t("même technicien","same technician"):c.reason==="absence"?t("technicien indisponible","technician unavailable"):t("même équipement","same equipment"))+")";});
   return t("Double réservation refusée : ","Double booking refused: ")+items.join(" ; ")+". "+t("Rien n’a été enregistré.","Nothing was saved.");
  }
  if(e.code==="proposal_unavailable")return t("Cette proposition n’est plus d’actualité (déjà traitée, écartée ou signal disparu). Rien n’a été enregistré : la vue est actualisée.","This proposal is no longer current (already handled, dismissed or signal gone). Nothing was saved: the view has been refreshed.");
  if(e.code==="planning_unavailable")return t("Planification indisponible (migration v10 non appliquée). Rien n’a été enregistré.","Scheduling unavailable (migration v10 not applied). Nothing was saved.");
  if(e.code==="planning_limit")return t("Limite du journal de planification atteinte sur cette démonstration.","Planning log limit reached on this demo.");
  if(e.code==="invalid_request"){const r={"outside working hours":["en dehors de la plage 07:00–20:00","outside 07:00–20:00"],"outside planning horizon":["hors de l’horizon de planification (−30 j à +1 an)","outside the planning horizon (−30 d to +1 year)"],"invalid duration":["durée invalide","invalid duration"],"equipment required":["un équipement est requis pour ce type","equipment is required for this type"],"unchanged technician":["technicien inchangé","technician unchanged"],"invalid title":["intitulé de 3 à 80 caractères","title of 3 to 80 characters"],"invalid reason":["motif de 3 à 200 caractères","reason of 3 to 200 characters"],"invalid note":["compte rendu de 300 caractères au plus","report of at most 300 characters"],"no free slot":["aucun créneau libre proposé : choisissez un jour et une heure","no free slot proposed: choose a day and time"],"invalid dossier":["dossier non accessible","file not accessible"]}[e.payload?.reason];return t("Saisie refusée","Input refused")+(r?" : "+t(r[0],r[1]):"")+".";}
  return e.message;
 }
 async function decide(payload,box,done){
  status.textContent="";
  try{
   const res=await request("/api/planning",payload);
   st.selected=res.slot?res.slot.id:null;if(!res.slot)detail.hidden=true;
   if(res.slot){const [start,days]=range(),day=res.slot.start.slice(0,10);if(day<start||day>=addDays(start,days))st.anchor=day;}
   await load(true);if(!st.disposed)status.textContent=done;
  }catch(e){
   if(e.code==="stale_state"||e.code==="proposal_unavailable"){detail.hidden=true;await load(true);if(!st.disposed)status.textContent=explain(e);return;}
   const msg=E("p",explain(e),"planning-error");msg.setAttribute("role","alert");box.querySelector(".planning-confirm")?.remove();box.querySelector(".planning-error")?.remove();box.append(msg);
  }
 }
 function openDetail(s,focus){
  st.selected=s.id;form.hidden=true;detail.replaceChildren();detail.hidden=false;
  const head=E("div",null,"module-heading"),h=E("h4",s.title),close=E("button",t("Fermer","Close"),"secondary");close.type="button";close.addEventListener("click",()=>{detail.hidden=true;st.selected=null;body.querySelector('[data-slot="'+s.id+'"]')?.focus();});
  head.append(h,close);detail.setAttribute("aria-label",s.title);
  const dl=E("dl",null,"planning-facts");
  const fact=(k,v)=>{dl.append(E("dt",k),E("dd",v));};
  fact(t("Type","Type"),pick(KIND,s.kind));fact(t("Date","Date"),dayLabel(s.start.slice(0,10),{weekday:"long",day:"numeric",month:"long"})+" · "+timeRange(s));
  fact(t("Équipement","Equipment"),equipmentName(s)+(s.equipment?" · "+s.equipment.service:""));fact(t("Technicien","Technician"),techName(s));
  fact(t("État","State"),pick(STATE,s.state));fact(t("Origine","Origin"),s.origin==="synthetic_plan"?t("Démo fictive : plan hebdomadaire synthétique","Fictional demo: synthetic weekly plan"):s.origin==="ai_accepted"?t("Proposition IA validée par le responsable biomédical","AI proposal approved by the biomedical manager"):s.kind==="absence"?t("Indisponibilité déclarée","Declared unavailability"):t("Enregistrée par un utilisateur","Recorded by a user"));
  if(s.basis)fact(t("Fondement de la proposition","Proposal basis"),basisText(s.basis));
  if(s.parts?.length)fact(t("Pièces prévues","Planned parts"),s.parts.map(partText).join(" ; "));
  if(s.dossier)fact(t("Dossier d’intervention","Intervention file"),s.dossier.id+" · "+s.dossier.kind+" · "+s.dossier.state);
  if(s.note)fact(t("Compte rendu","Report"),s.note);if(s.reason)fact(t("Motif d’annulation","Cancellation reason"),s.reason);
  detail.append(head,dl);
  const acts=E("div",null,"planning-actions");
  const day=s.start.slice(0,10),time=s.start.slice(11);
  if(s.actions.includes("reschedule")){
   const box=E("fieldset"),date=E("input"),tm=select(timeOptions(),time),dur=select(durationOptions(),String(s.minutes));date.type="date";date.value=day;date.required=true;
   const go=E("button",t("Déplacer…","Reschedule…"),"secondary");go.type="button";
   box.append(E("legend",t("Déplacer le créneau","Reschedule the slot")),field(t("Jour","Day"),date),field(t("Heure","Time"),tm),field(t("Durée","Duration"),dur),go);
   go.addEventListener("click",()=>{if(!date.value)return date.focus();const when=date.value+"T"+tm.value,mins=Number(dur.value);
    confirmStep(box,t("Déplacer au ","Move to ")+dayLabel(date.value,{weekday:"long",day:"numeric",month:"long"})+" "+tm.value+" ("+mins+" min) ?",()=>decide({action:"reschedule",slot_id:s.id,expected_version:s.version,start:when,minutes:mins},box,t("Créneau déplacé.","Slot rescheduled.")));});
   acts.append(box);
  }
  if(s.actions.includes("assign")){
   const box=E("fieldset"),who=select([["",t("Non assigné","Not assigned")],...(st.data.technicians||[]).map(x=>[x.id,x.name])],s.technician?.id||"");
   const go=E("button",s.technician?t("Réassigner…","Reassign…"):t("Assigner…","Assign…"),"secondary");go.type="button";
   box.append(E("legend",t("Technicien assigné","Assigned technician")),field(t("Technicien","Technician"),who),go);
   go.addEventListener("click",()=>{const label=who.selectedOptions[0].textContent;
    confirmStep(box,t("Assigner ce créneau à ","Assign this slot to ")+label+" ?",()=>decide({action:"assign",slot_id:s.id,expected_version:s.version,technician:who.value||null},box,t("Assignation enregistrée.","Assignment saved.")));});
   acts.append(box);
  }
  if(s.actions.includes("start")){
   const box=E("fieldset"),go=E("button",t("Démarrer l’intervention…","Start the intervention…"));go.type="button";
   box.append(E("legend",t("Démarrage","Start")),go);
   go.addEventListener("click",()=>confirmStep(box,t("Marquer l’intervention comme commencée ? Aucune commande n’est envoyée à l’équipement.","Mark the intervention as started? No command is sent to the equipment."),()=>decide({action:"start",slot_id:s.id,expected_version:s.version},box,t("Intervention démarrée.","Intervention started."))));
   acts.append(box);
  }
  if(s.actions.includes("complete")){
   const box=E("fieldset"),txt=E("textarea");txt.maxLength=300;txt.rows=2;
   const go=E("button",t("Terminer…","Complete…"));go.type="button";
   box.append(E("legend",t("Clôture du créneau","Complete the slot")),field(t("Compte rendu (facultatif, 300 caractères, sans donnée patient)","Report (optional, 300 characters, no patient data)"),txt),go);
   go.addEventListener("click",()=>confirmStep(box,t("Clôturer ce créneau ? L’action est tracée et ne peut pas être annulée.","Complete this slot? The action is traced and cannot be undone."),()=>decide({action:"complete",slot_id:s.id,expected_version:s.version,note:txt.value.trim()},box,t("Créneau terminé.","Slot completed."))));
   acts.append(box);
  }
  if(s.actions.includes("cancel")){
   const box=E("fieldset"),reason=E("input");reason.maxLength=200;reason.minLength=3;
   const go=E("button",t("Annuler le créneau…","Cancel the slot…"),"danger");go.type="button";
   box.append(E("legend",t("Annulation","Cancellation")),field(t("Motif (3 à 200 caractères)","Reason (3 to 200 characters)"),reason),go);
   go.addEventListener("click",()=>{if(reason.value.trim().length<3){reason.focus();return;}
    confirmStep(box,t("Annuler ce créneau ? Le motif est conservé dans l’historique.","Cancel this slot? The reason is kept in the history."),()=>decide({action:"cancel",slot_id:s.id,expected_version:s.version,reason:reason.value.trim()},box,t("Créneau annulé.","Slot cancelled.")));});
   acts.append(box);
  }
  if(!s.actions.length)acts.append(E("p",s.state==="done"||s.state==="cancelled"?t("Créneau clôturé : consultation seule.","Closed slot: read only."):t("Consultation seule pour votre rôle.","Read only for your role."),"muted"));
  detail.append(acts);
  if(Array.isArray(s.history)){
   const d=E("details"),sum=E("summary",t("Historique du créneau","Slot history")+" ("+s.history.length+")"),ol=E("ol",null,"planning-history");d.append(sum,ol);
   if(!s.history.length)ol.append(E("li",t("Plan fictif, aucune décision humaine enregistrée.","Fictional plan, no human decision recorded.")));
   for(const h of s.history){
    const when=new Intl.DateTimeFormat(lang(),{timeZone:"Europe/Paris",day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"}).format(new Date(h.timestamp_utc));
    let extra="";if(h.action==="create"&&h.data.origin==="ai_accepted")extra=" · "+t("proposition IA validée","AI proposal approved");else if(h.action==="absence")extra=" · "+h.data.start.replace("T"," ")+" ("+h.data.minutes+" min)";else if(h.action==="reschedule")extra=" · "+h.data.previous_start.replace("T"," ")+" → "+h.data.start.replace("T"," ");
    else if(h.action==="assign")extra=" · "+(h.technician||t("non assigné","unassigned"));else if(h.action==="cancel")extra=" · "+h.data.reason;
    ol.append(E("li",when+" · "+pick(ACTION,h.action)+" · "+pick(ROLE,h.role)+extra));
   }
   detail.append(d);
  }
  if(focus){detail.focus();detail.scrollIntoView({block:"nearest"});}
 }
 function openCreate(){
  const d=st.data;detail.hidden=true;form.replaceChildren();form.hidden=false;
  const head=E("div",null,"module-heading"),close=E("button",t("Fermer","Close"),"secondary");close.type="button";close.addEventListener("click",()=>{form.hidden=true;createBtn.focus();});
  head.append(E("h4",t("Nouveau créneau de maintenance","New maintenance slot")),close);
  const box=E("fieldset"),kind=select(Object.keys(KIND).map(k=>[k,pick(KIND,k)]),"preventif");
  const eq=select([["",t("Aucun (stock ou contrôle général)","None (stock or general check)")],...d.equipment.map(q=>[q.id,q.id+" · "+family(q.family)+" · "+q.service])],d.equipment[0]?.id||"");
  const title=E("input");title.maxLength=80;title.minLength=3;title.required=true;
  const date=E("input");date.type="date";date.required=true;date.value=st.view==="day"?st.anchor:(d.today>=d.start?d.today:d.start);
  const tm=select(timeOptions(),"09:00"),dur=select(durationOptions(),"60"),who=select([["",t("Non assigné","Not assigned")],...(d.technicians||[]).map(x=>[x.id,x.name])],"");
  const go=E("button",t("Créer…","Create…"));go.type="button";
  box.append(E("legend",t("Créneau","Slot")),field(t("Type","Type"),kind),field(t("Équipement","Equipment"),eq),field(t("Intitulé (3 à 80 caractères, sans donnée patient)","Title (3 to 80 characters, no patient data)"),title),field(t("Jour","Day"),date),field(t("Heure","Time"),tm),field(t("Durée","Duration"),dur),field(t("Technicien","Technician"),who),go);
  go.addEventListener("click",()=>{if(title.value.trim().length<3)return title.focus();if(!date.value)return date.focus();
   const payload={action:"create",kind:kind.value,equipment_id:eq.value||null,title:title.value.trim(),start:date.value+"T"+tm.value,minutes:Number(dur.value),technician:who.value||null};
   confirmStep(box,t("Créer « ","Create “")+payload.title+t(" » le "," ” on ")+dayLabel(date.value,{weekday:"long",day:"numeric",month:"long"})+" "+tm.value+" ?",async()=>{await decide(payload,box,t("Créneau créé.","Slot created."));if(!box.querySelector(".planning-error"))form.hidden=true;});});
  form.append(head,box);form.focus();
 }
 load();
 return {refresh:()=>load(true),render:()=>{syncChrome();if(st.data){renderFilters();renderBody();renderInsight();const s=st.selected&&st.data.slots.find(x=>x.id===st.selected);if(s&&!detail.hidden)openDetail(s,false);}},
  dispose(){st.disposed=true;st.seq++;root.replaceChildren();}};
};
})();
