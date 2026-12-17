"""Read-only notification snapshot from authorized demo sources."""
from .access_policy import Role
from .equipment_monitor import replay
from .inventory_demo import READ_ROLES
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from . import maintenance_planning as planning

def notifications(principal,workflow,inventory,telemetry):
    items=[]
    def add(ident,kind,severity,label,detail,destination):
        items.append({"id":ident,"kind":kind,"severity":severity,"label":label,"detail":detail,"destination":destination})
    for task in workflow.task_view(principal):
        if task["actions"]:
            add("case-"+task["resource_id"],"case","info","Dossier à traiter",task["resource_id"],"business-panel")
    if principal.role in READ_ROLES:
        for item in inventory.snapshot(principal)["items"]:
            if item["quantity"] is not None and item["quantity"]<=item["minimum"]:
                add("stock-"+item["sku"],"stock","warning","Stock sous le seuil",item["sku"]+" · "+str(item["quantity"])+"/"+str(item["minimum"]),"inventory-panel")
    if principal.role not in {Role.FINANCE,Role.PROCUREMENT,Role.SUPPLIER}:
        for d in replay(principal,7)["devices"]:
            state=d["status"]
            if state in {"red","orange","gray"}:
                label={"red":"Alerte critique simulée","orange":"Vigilance simulée","gray":"Contrôle de réception du signal"}[state]
                add("replay-"+d["id"],"replay","critical" if state=="red" else "warning",label,d["id"],"equipment-monitor")
    if planning.can_view(principal):
        try:
            events=workflow.planning_events()
        except planning.PlanningUnavailable:
            events=None
        if events is not None:
            now=datetime.now(ZoneInfo("Europe/Paris")).replace(tzinfo=None)
            slots=[x for x in planning.fold(events,now.date()-timedelta(days=7),9) if planning.visible_slot(principal,x)]
            if principal.role==Role.TECHNICIAN:
                slots=[x for x in slots if x.get("technician")==principal.identity]
            labels={"overdue":("critical","Intervention planifiée en retard"),"late_start":("warning","Intervention planifiée non démarrée"),
                    "reminder":("info","Rappel : intervention planifiée")}
            for a in planning.alerts(slots,now)[:10]:
                severity,label=labels[a["type"]]
                add("planning-"+a["type"]+"-"+a["slot_id"],"planning",severity,label,a["start"].replace("T"," ")+" · "+a["title"],"planning-panel")
    if principal.role in {Role.ADMIN,Role.MANAGER} and telemetry.snapshot()["readiness_alert_active"]:
        add("service-readiness","service","critical","Alerte de disponibilité API","Readiness","monitor-panel")
    priority={"critical":0,"warning":1,"info":2}
    items.sort(key=lambda i:(priority[i["severity"]],i["id"]))
    return {"scope":"authorized_demo_snapshot","total":len(items),"priority":sum(i["severity"]!="info" for i in items),"items":items[:40]}
