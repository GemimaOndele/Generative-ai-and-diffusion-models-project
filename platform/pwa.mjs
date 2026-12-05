// Browser-mediated installation, only if supported. No account data persistence.
const button=document.getElementById("install-app");
const status=document.getElementById("pwa-status");
let promptEvent=null;
const standalone=()=>window.matchMedia("(display-mode: standalone)").matches || navigator.standalone===true;
function update(){
 if(standalone()){button.hidden=true;status.textContent="Console en mode application";}
 else if(!navigator.onLine){status.textContent="Hors ligne — démonstration locale";}
 else if(navigator.serviceWorker?.controller){status.textContent="Console hors ligne prête";}
 else{status.textContent="Mode web — cache non confirmé";}
}
window.addEventListener("beforeinstallprompt",event=>{
 event.preventDefault();promptEvent=event;button.hidden=false;
});
button.addEventListener("click",async()=>{
 if(!promptEvent)return;
 const event=promptEvent;promptEvent=null;button.hidden=true;
 try{await event.prompt();await event.userChoice;}catch{/* browser decides availability */}
 update();
});
window.addEventListener("appinstalled",()=>{promptEvent=null;update();});
window.addEventListener("online",update);
window.addEventListener("offline",update);
if("serviceWorker" in navigator && window.isSecureContext){
 navigator.serviceWorker.addEventListener("controllerchange",update);
 navigator.serviceWorker.register("./sw.js",{scope:"./"}).then(update).catch(()=>{
   if(navigator.serviceWorker.controller)update();else status.textContent="Mode web — hors ligne indisponible";
 });
}else{status.textContent="Mode web — contexte sécurisé requis";}
update();
