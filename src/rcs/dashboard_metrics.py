"""Role-scoped dashboard metrics computed from existing demo sources.

Scenario metrics describe explicitly fictional maintenance/planning records.
They are NOT clinical availability, real failure probabilities or invoices.
Recorded transactions and measured HTTP/CPU windows remain distinct.
"""
from collections import Counter
from math import ceil
from .access_policy import Role
from .equipment_monitor import replay
from .inventory_demo import READ_ROLES
from .research_evidence import research_evidence

# Deterministic teaching scenario: each equipment has a 720-hour observation
# window, with completed repair durations (hours) and fictional repair costs
# (euro cents). This is separate from the 8-point signal replay.
MAINTENANCE_SCENARIO = {
    "SIM-001": ((2.5, 12000), (3.5, 18000)),
    "SIM-002": ((1.5, 8000), (2.0, 10000)),
    "SIM-003": ((1.0, 6000), (2.5, 14000)),
    "SIM-004": ((5.0, 35000), (4.0, 28000)),
    "SIM-005": ((4.5, 30000), (3.5, 24000)),
    "SIM-006": ((1.5, 7500), (2.5, 12500)),
    "SIM-007": ((1.0, 5000), (1.5, 8500)),
    "SIM-008": ((3.0, 16000), (2.0, 11000)),
}
SCENARIO_HOURS = 720
DEMO_MONTHLY_BUDGET_CENTS = 1_500_000

def dashboard_metrics(principal, tasks, inventory, telemetry):
    result=[]
    def add(key,label,value,unit,source,note):
        result.append(dict(key=key,label=label,value=value,unit=unit,source=source,note=note))
    scope="workflow_demo"
    kinds=Counter(t["kind"] for t in tasks)
    add("visible_cases","Dossiers du métier",len(tasks),"count",scope,"Dossiers autorisés, comptés côté serveur.")
    add("completed_actions","Dossiers sans action en attente",sum(not t["actions"] for t in tasks),"count",scope,"Absence d'action autorisée pour ce métier, pas une preuve de clôture.")
    if principal.role not in {Role.FINANCE,Role.PROCUREMENT,Role.SUPPLIER}:
        snap=replay(principal,7)
        devices=snap["devices"]
        events=[e for d in devices for e in d["events"]]
        received=[e for e in events if e["received_utc"] is not None]
        counts=Counter(d["status"] for d in devices)
        source="synthetic_replay"
        add("normal","Équipements normaux · rejeu",counts["green"],"count",source,"Dernier point du scénario synthétique.")
        add("watch","Équipements en vigilance · rejeu",counts["orange"],"count",source,"Dernier point du scénario synthétique.")
        add("critical","Équipements critiques · rejeu",counts["red"],"count",source,"Dernier point du scénario synthétique.")
        add("coverage","Réception des signaux · rejeu",round(100*len(received)/len(events),1),"percent",source,"Points reçus / points attendus, pas disponibilité clinique.")
        add("received","Signaux reçus · rejeu",len(received),"count",source,"Nombre de points avec réception dans le scénario.")
        add("expected","Signaux attendus · rejeu",len(events),"count",source,"Huit points par équipement visible.")
        if received:
            durations=sorted(e["simulated_latency_ms"] for e in received)
            add("replay_p95","Délai de réception P95 · rejeu",durations[ceil(.95*len(durations))-1],"ms",source,"Délais synthétiques, distincts des mesures réseau réelles.")
        if principal.role in {Role.ADMIN,Role.MANAGER,Role.TECHNICIAN}:
            repairs=[r for d in devices for r in MAINTENANCE_SCENARIO[d["id"]]]
            downtime=sum(r[0] for r in repairs)
            window=SCENARIO_HOURS*len(devices)
            synthetic="maintenance_scenario"
            add("mttr","MTTR · scénario",round(downtime/len(repairs),2),"h",synthetic,"Durée moyenne de réparation des interventions fictives.")
            add("mtbf","Temps de fonctionnement / panne · scénario",round((window-downtime)/len(repairs),2),"h",synthetic,"Estimateur de MTBF sur 720 h fictives par machine.")
            add("availability","Disponibilité · scénario",round((window-downtime)*100/window,2),"percent",synthetic,"Disponibilité calculée à partir des durées de réparation fictives.")
            add("maintenance_cost","Coût de maintenance · scénario",sum(r[1] for r in repairs),"cents",synthetic,"Somme des coûts des réparations fictives, hors transactions.")
    if principal.role in READ_ROLES:
        stock=inventory.snapshot(principal)
        source="inventory_demo"
        requests=stock["requests"]
        add("stock_units","Unités en stock",sum(i["quantity"] for i in stock["items"] if i["quantity"] is not None),"count",source,"Quantités du catalogue de démonstration persistant.")
        add("low_stock","Références à réapprovisionner",sum(i["quantity"] is not None and i["quantity"]<=i["minimum"] for i in stock["items"]),"count",source,"Seuils enregistrés du catalogue fictif.")
        if principal.role in {Role.ADMIN,Role.FINANCE,Role.PROCUREMENT,Role.MANAGER}:
            add("orders","Commandes enregistrées",sum(r["state"] in {"ordered","received"} for r in requests),"count",source,"Commandes simulées, sans achat réel.")
            add("pending_orders","Demandes ouvertes",sum(r["state"] in {"submitted","approved","ordered"} for r in requests),"count",source,"Demandes de stock non clôturées.")
            add("committed","Engagements simulés",sum(r["total_cents"] for r in requests if r["state"] in {"approved","ordered","received"}),"cents",source,"Somme des demandes approuvées, commandées ou reçues.")
            add("received_value","Valeur des réceptions simulées",sum(r["total_cents"] for r in requests if r["state"]=="received"),"cents",source,"Valeur catalogue des réceptions; pas de paiement.")
            if principal.role==Role.FINANCE:
                # Budget reference is a separate teaching scenario, not the ledger.
                add("demo_budget","Budget mensuel · scénario",DEMO_MONTHLY_BUDGET_CENTS,"cents","planning_scenario","Hypothèse pédagogique fixe, indépendante des commandes et factures.")
    if principal.role in {Role.FINANCE,Role.PROCUREMENT,Role.SUPPLIER}:
        quotes=[t["quote_cents"] for t in tasks if type(t.get("quote_cents")) is int]
        add("quotes","Devis chiffrés",len(quotes),"count",scope,"Dossiers chiffrés visibles par ce métier.")
        add("quote_total","Montant des devis visibles",sum(quotes),"cents",scope,"Somme des devis autorisés, hors paiements.")
    if principal.role==Role.ADMIN:
        tech=telemetry.snapshot()
        source="observed_http"
        add("http_requests","Requêtes HTTP observées",tech["n"],"count",source,"Fenêtre bornée de l'instance.")
        add("http_errors","Erreurs serveur",tech["server_errors"],"count",source,"Codes HTTP 5xx observés.")
        if tech["p95_ms"] is not None:
            add("http_p95","Latence HTTP P95",tech["p95_ms"],"ms",source,"Temps HTTP mesuré, distinct du rejeu.")
        ai=tech["assistant"]
        add("ai_generations","Générations IA observées",ai["statuses"].get("generated",0),"count","observed_ai","Réponses générées dans la fenêtre instrumentée.")
        add("ai_measured","Générations chronométrées",ai["measured_generations"],"count","observed_ai","Nombre de mesures de latence IA.")
        if ai["p95_ms"] is not None:
            add("ai_p95","Latence IA P95",ai["p95_ms"],"ms","observed_ai","Générations chronométrées, fenêtre de cette instance.")
        if ai["cpu_total_ms"] is not None:
            add("cpu_time","CPU cumulé des générations",round(ai["cpu_total_ms"]/1000,3),"s","observed_ai","Temps CPU mesuré, pas une consommation électrique.")
            add("energy_estimate","Énergie CPU · estimation",round(ai["cpu_total_ms"]*15*1.2/3600000,6),"wh","energy_estimate","Hypothèses: 15 W et PUE 1,2. Pas une mesure physique.")
    if principal.role in {Role.ADMIN,Role.MANAGER,Role.TECHNICIAN}:
        for report in research_evidence():
            for metric in report["metrics"]:
                add(metric["key"],metric["label"],metric["value"],metric["unit"],
                    "versioned_research_evidence",report["scope"]+" SHA-256 du rapport : "+report["sha256"])
    return result
