"""Deterministic multi-tool briefing. No mutations or clinical recommendations."""
from .notification_center import notifications

def briefing(principal,workflow,inventory,telemetry,language="fr"):
    data=notifications(principal,workflow,inventory,telemetry)
    en=language=="en"
    label={"case":("Consulter le dossier","Review the case","open_cases"),
           "stock":("Vérifier le stock","Review stock","open_inventory"),
           "replay":("Examiner le rejeu","Review simulated replay","open_fleet"),
           "service":("Consulter les traces techniques","Review technical traces","open_monitor"),
           "planning":("Consulter le planning de maintenance","Review the maintenance schedule","open_planning")}
    steps=[]
    for row in data["items"][:8]:
        fr,english,destination=label[row["kind"]]
        steps.append({"label":english if en else fr,"detail":row["detail"],"severity":row["severity"],
                      "source":row["kind"],"destination":destination})
    text=(f"{data['total']} items in your authorized workspace, including {data['priority']} priority items. Review the proposed steps. No changes were made; replay data is synthetic."
          if en else f"{data['total']} éléments dans votre espace autorisé, dont {data['priority']} prioritaires. Consultez les étapes proposées. Aucune modification exécutée ; les données de rejeu sont synthétiques.")
    return {"text":text,"agent_plan":steps,"scope":"authorized_demo_briefing","method":"deterministic_multi_tool_plan",
            "actions":[],"mutation_executed":False,"requires_human_review":True}
