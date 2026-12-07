"""Bounded, read-only maintenance assistant for the synthetic replay.
No generative model, clinical recommendation, real forecast or equipment command.
"""
from .equipment_monitor import TECHNICAL, replay, visible

QUESTIONS = (
    "Quel est l'état du flux ?",
    "Quelle est la tendance ?",
    "Quelle action de maintenance proposer ?",
    "Pourquoi une donnée est-elle ND ?",
)


def answer(principal, equipment_id, step, question, *, equipment_reader=False):
    permitted_role = bool(visible(principal)) if equipment_reader else principal.role in TECHNICAL
    if not permitted_role or not principal.active or principal.organisation != "DEMO" or "RAD" not in principal.services:
        raise PermissionError("operation denied")
    if not isinstance(equipment_id, str) or type(step) is not int or not 0 <= step < 8 or not isinstance(question, str) or not 1 <= len(question) <= 180:
        raise ValueError("invalid request")
    snapshot = replay(principal, step)
    device = next((d for d in snapshot["devices"] if d["id"] == equipment_id), None)
    if device is None:
        raise PermissionError("operation denied")
    base = {"equipment_id": equipment_id, "step": step, "scope": "synthetic_replay_only", "method": "bounded_rules_not_llm", "real_failure_probability": None, "remaining_useful_life": None, "actions": [], "sources": ["RCS-38 : équipement et rejeu synthétique", "RCS-39 : validation humaine"]}
    if question not in QUESTIONS:
        return dict(base, abstention=True, text="Question hors périmètre. Sélectionnez une question de démonstration ; aucune saisie libre n'est conservée.", next_index=None)
    events = device["events"]
    latest = events[-1]["value"]
    tail = [e["value"] for e in events[-3:]]
    projected = None if len(tail) != 3 or any(v is None for v in tail) else round(max(0, min(100, tail[-1] + (tail[-1] - tail[0]) / 2)), 1)
    status = device["status"]
    recommendations = {
        "gray": "Vérifier la disponibilité et la provenance des données avec le technicien ; ne pas conclure à un état normal.",
        "green": "Conserver la surveillance de démonstration et la traçabilité du dossier.",
        "orange": "Proposer une revue technique du dossier et une vérification des données avant toute décision.",
        "red": "Soumettre le dossier à la qualification du technicien et à la validation du responsable biomédical ; aucun arrêt ni achat automatique.",
    }
    if question == QUESTIONS[0]:
        text = f"État simulé : {status}. Indice abstrait : {latest if latest is not None else 'ND'}. Latence capteur réelle : ND."
    elif question == QUESTIONS[1]:
        text = (f"Projection pédagogique au point suivant : {projected:g}/100, à partir de trois points consécutifs (pente moyenne)." if projected is not None else "Projection ND : trois mesures consécutives valides sont nécessaires.") + " Ce n'est pas une probabilité de panne ni une prévision clinique."
    elif question == QUESTIONS[2]:
        text = recommendations[status]
    else:
        text = "ND signifie donnée absente, invalide ou non mesurée. Une absence n'est jamais un état vert. Aucun capteur réel n'est raccordé."
    return dict(base, abstention=question == QUESTIONS[1] and projected is None, text=text, next_index=projected if question == QUESTIONS[1] else None)
