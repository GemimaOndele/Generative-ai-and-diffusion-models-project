"""Read-only, bounded replay of synthetic equipment monitoring. No live sensors."""
from datetime import datetime,timezone,timedelta
from collections import Counter
import math
import time
from .access_policy import Role
from .replay_forecast import forecast

DEVICES=(
 ("SIM-001","Respirateur","Réanimation",(24,30,34,41,52,61,73,82)),
 ("SIM-002","Incubateur","Néonatologie",(20,23,25,24,28,30,34,31)),
 ("SIM-003","Échographe","Maternité",(14,21,22,25,31,37,43,48)),
 ("SIM-004","IRM","Radiologie",(20,23,25,31,41,48,53,60)),
 ("SIM-005","Scanner","Radiologie",(20,21,24,23,None,None,None,None)),
 ("SIM-006","Pompe à perfusion","Réanimation",(19,22,31,35,43,58,75,88)),
 ("SIM-007","Moniteur multiparamétrique","Réanimation",(22,25,28,26,29,30,31,32)),
 ("SIM-008","Équipement de laboratoire","Laboratoire",(23,26,29,33,40,44,55,59)),
)
ROLE_FOCUS={
 Role.ADMIN:"Supervision globale et administration (lecture transverse)",
 Role.MANAGER:"Pilotage du parc et validation technique",
 Role.TECHNICIAN:"Surveillance, anomalies et interventions",
 Role.CLINICAL:"Équipements de radiologie et signalement",
 Role.OPERATOR:"Équipements de radiologie et signalement",
 Role.MIDWIFE:"Équipements de maternité et néonatologie",
 Role.FINANCE:"Budgets et décisions financières",
 Role.PROCUREMENT:"Remplacements et demandes de devis",
 Role.SUPPLIER:"Devis attribués uniquement",
}
TECHNICAL={Role.ADMIN,Role.MANAGER,Role.TECHNICIAN}
MEDIA={
 "SIM-003":[{"id":"US-PHANTOM-01","type":"video","nature":"documentaire réel, fantôme de test échographique sans audio","path":"/media/US-PHANTOM-01.webm","source":"https://commons.wikimedia.org/wiki/File:Imaging_video_taken_on_a_COVID-19_lung_ultrasound_phantom.webm","license":"CC BY 4.0","author":"James R. McLaughlan, Lewis Howell, Nicola Ingram","license_url":"https://creativecommons.org/licenses/by/4.0/","brand":None}],
 "SIM-004":[{"id":"MRI-PHANTOM-01","type":"video_audio","nature":"documentaire réel, fantôme hors scanner","path":"/media/MRI-PHANTOM-01.webm","source":"https://commons.wikimedia.org/wiki/File:Motion_Phantom_in_Head_Coil_of_MR_Scanner.ogv","license":"CC BY-SA 3.0","brand":None}],
 "SIM-005":[{"id":"CT-VID-01","type":"video","nature":"documentaire réel, vidéo sans audio","path":"/media/CT-VID-01.webm","source":"https://commons.wikimedia.org/wiki/File:CT-Rotation.ogv","license":"CC BY-SA 3.0","brand":None}],
}
PHOTOS={"SIM-001":{"title":"Dräger Evita 2 dura — photographie documentaire","author":"Hanno H. Endres","license":"CC BY-SA 3.0","source":"https://commons.wikimedia.org/wiki/File:Draeger_evita_dura_respirator.jpg","sha256":"ed2496fdfc135cea77f2400c8aa98e57f6e2fa444cd87fabcb1504dfd34d61d5"},"SIM-002":{"title":"Incubateur — photographie documentaire","author":"Amuzujoe","license":"CC BY-SA 4.0","source":"https://commons.wikimedia.org/wiki/File:Incubator_04.jpg","sha256":"6ac49752228e08ff395dd698f0b9458b7b635d3c1f6a0484a20aa43105a497c9"},"SIM-005":{"title":"Scanner CT — composants internes","author":"ChumpusRex ; source Commons importée par Bjecas","license":"CC BY-SA 3.0","source":"https://commons.wikimedia.org/wiki/File:Ct-internals.jpg","sha256":"24f3968c96f491f8d8cc368402471bef50bea972c34f81ba8ae2b3b43b004ce7"}}
PHOTOS.update({"SIM-003":{"title":"Échographe — photographie documentaire","author":"Shixart1985","license":"CC BY 2.0","source":"https://commons.wikimedia.org/wiki/File:Ultrasound_machine_setup_in_a_clean_medical_room.jpg","sha256":"0825ab2f7fc41466b63c3a854f55281924411832dd7a6ee7e3e6b2d2859e77e7","license_url":"https://creativecommons.org/licenses/by/2.0/"},"SIM-004":{"title":"IRM 1,5 T — photographie documentaire","author":"Sergei.Verzilin","license":"CC BY-SA 4.0","source":"https://commons.wikimedia.org/wiki/File:MRI_1.5_Tesla.jpg","sha256":"df5fc457f46461678d8ad011d0d8bb0163659b666dd1d3f1c8f7c571356b0c9d","license_url":"https://creativecommons.org/licenses/by-sa/4.0/"},"SIM-008":{"title":"Analyseur Cobas — photographie documentaire","author":"Lazborn","license":"CC0 1.0","source":"https://commons.wikimedia.org/wiki/File:Cobas_machine.jpg","sha256":"2ee22d5178acde8d0788b6358c1ac7eeb2f2fe71d49f8727ba4f39f00d32bb6f","license_url":"https://creativecommons.org/publicdomain/zero/1.0/"}})
PHOTOS.update({"SIM-006":{"title":"Pompe à perfusion B. Braun — photographie documentaire","author":"Dctrzl","license":"CC BY-SA 4.0","source":"https://commons.wikimedia.org/wiki/File:Infusomat_BBraun.jpg","sha256":"d7809abf5c23b5387b18090f2ba5e31eac79a8dbc9654bcfb48b96a33f86dbce","license_url":"https://creativecommons.org/licenses/by-sa/4.0/"},"SIM-007":{"title":"Moniteur multiparamétrique — photographie documentaire (écran DEMO)","author":"副局長","license":"CC BY-SA 4.0","source":"https://commons.wikimedia.org/wiki/File:PatientMonitor-1.jpg","sha256":"ae041f0581b933a39603451e26684158851e558aaefcf6e0ce3ccc5df4c8ae5a","license_url":"https://creativecommons.org/licenses/by-sa/4.0/"}})
def visible(principal):
    if not principal.active or principal.organisation!="DEMO" or "RAD" not in principal.services:
        return ()
    if principal.role in TECHNICAL:
        return DEVICES
    if principal.role in (Role.CLINICAL,Role.OPERATOR):
        return tuple(d for d in DEVICES if d[2]=="Radiologie")
    if principal.role==Role.MIDWIFE:
        return tuple(d for d in DEVICES if d[2] in ("Maternité","Néonatologie"))
    return ()
def status(v):
    return "gray" if v is None else "red" if v>=75 else "orange" if v>=40 else "green"
def replay(principal,step,now=None):
    if type(step) is not int or not 0<=step<8:
        raise ValueError("invalid step")
    start=time.perf_counter()
    now=now or datetime.now(timezone.utc)
    rows=[]
    for j,(ident,family,service,sequence) in enumerate(visible(principal)):
        events=[]
        for i,v in enumerate(sequence[:step+1]):
            received=datetime(2026,1,1,10,0,tzinfo=timezone.utc)+timedelta(seconds=i*2)
            lag=80*(1)+int(ident[-2:])*17+i*11
            sent=received-timedelta(milliseconds=lag)
            events.append({"sequence":i,"event_utc":sent.isoformat(),"received_utc":received.isoformat() if v is not None else None,"simulated_latency_ms":lag if v is not None else None,"value":v,"status":status(v),"log":"fixture reçue" if v is not None else "fixture absente"})
        last=events[-1]
        rows.append({"id":ident,"family":family,"service":service,"project_priority":ident in {"SIM-001","SIM-002","SIM-006","SIM-007"},"status":last["status"],"value":last["value"],"events":events,"forecast":[forecast([e["value"] for e in events],h) for h in (1,2)],"documentary_photo":dict(PHOTOS[ident],path="/media/"+ident+".jpg") if ident in PHOTOS else None,"documentary_media":MEDIA.get(ident,[]) if principal.role in TECHNICAL else [],"real_sensor_status":"ND","real_sensor_latency_ms":None,"real_sensor_age_seconds":None})
    return {"scope":"synthetic_replay_not_live","role":principal.role.value,"focus":ROLE_FOCUS[principal.role],"step":step,"snapshot_utc":now.isoformat(),"devices":rows,"counts":dict(Counter(r["status"] for r in rows)),"server_processing_ms":round((time.perf_counter()-start)*1000,3),"real_sensor_latency_ms":None,"real_sensor_freshness":"ND","limitations":"Horodatages de rejeu et délais simulés. Pas de capteur réel, de diagnostic ni de commande."}
