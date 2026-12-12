# TP09 — Instrumentation LLM / Multi-LLM

## Périmètre de cette contribution

Cette contribution instrumente les appels du parcours Multi-LLM J2 déjà présent dans
`src/orchestrator.py`. Elle ne remplace ni le monitoring applicatif transversal,
ni les vues d'administration, ni le protocole scientifique TP06/TP08.

## Événement JSONL

Le sink `src.tp09_observability.JsonlTraceSink` écrit un événement
`tp09.llm_trace.v1` par appel. Il corrèle `run_id`, `request_id` et
`trace_id`, et conserve horodatage UTC, stratégie, modèle/fournisseur/version,
statut, latence, tokens, coût connu, décision, types d'erreur et empreintes.

Les prompts, réponses, contextes, secrets et données personnelles ne sont pas
copiés dans le journal. Les coûts/tokens inconnus restent `null` (ND), jamais
estimés. Le coût distant ne devient mesurable que si le fournisseur renvoie
l'usage et qu'un tarif vérifié est configuré.

## Activation

Le backend qui construit l'orchestrateur peut injecter le callback :

```python
from src.tp09_observability import JsonlTraceSink
from src.orchestrator import Orchestrator

sink = JsonlTraceSink("experiments/results/tp09_llm_traces.jsonl")
orchestrator = Orchestrator(model_a, model_b, trace_sink=sink)
```

Le callback est facultatif pour préserver la compatibilité des scripts existants.
Une erreur d'écriture de télémétrie ne doit pas transformer un résultat LLM en
échec métier ; elle est isolée de l'appel.

## Lecture et limites

`load_events(path)` relit les événements et refuse les versions de schéma
inconnues. Le fichier est une source de données pour le tableau de bord, pas un
dashboard lui-même. Les métriques p50/p95, taux de succès, fallback, alertes et
tests d'incident doivent être calculés sur un échantillon réel et daté. Aucun
seuil SLO n'est déclaré validé par cette instrumentation.

## Vérification

```bash
python -m unittest discover -s tests -p 'test_tp09_observability.py' -v
python -m unittest discover -s tests -p 'test_*.py' -v
```

Les tests du sink utilisent des traces synthétiques : ils valident le contrat et
la minimisation des données, pas une inférence LLM réelle ni des performances.
