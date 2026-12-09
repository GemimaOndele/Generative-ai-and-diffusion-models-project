"""Read-only notification snapshot from authorized demo sources."""
from .access_policy import Role
from .equipment_monitor import replay
from .inventory_demo import READ_ROLES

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
    if principal.role in {Role.ADMIN,Role.MANAGER} and telemetry.snapshot()["readiness_alert_active"]:
        add("service-readiness","service","critical","Alerte de disponibilité API","Readiness","monitor-panel")
    priority={"critical":0,"warning":1,"info":2}
    items.sort(key=lambda i:(priority[i["severity"]],i["id"]))
    return {"scope":"authorized_demo_snapshot","total":len(items),"priority":sum(i["severity"]!="info" for i in items),"items":items[:40]}
