# Tests

Les cas C3 et TP04 sont arrêtés prospectivement par coordination : `cases.csv` référence les 10 cas synthétiques C3 ; `experiments/test_cases.jsonl` contient les 10 cas fictifs TP04. Le manifeste de coordination RCS-81 référence leur SHA-256 ; le manifeste collectif reste pending pour empêcher toute autorisation live implicite. `experiments/tp04_cases.jsonl` demeure une fixture historique distincte ; aucun benchmark LLM live n'est autorisé par le seul gel.

Tests unitaires présents : `test_model_config.py` (identité A/B, droits, budget), `test_orchestrator.py` (mono, cascade, routing, refus), `test_scoring.py` (règle simple, latences/coûts connus), `test_baseline_mono.py` (RCS-61 : cinq fixtures de smoke test distinctes du benchmark J2), `test_compare_approaches.py` (RCS-22 : hypothèses et séparation J1/J2), `test_diffusion_adapter.py` (RCS-57 : variantes contrôlées et rejeu), `test_baseline_rules_ml.py` (RCS-55 : calibration train-only et rejeu notebook), plus les tests de structure du socle.

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
```

Ces tests vérifient le logiciel et l'orchestration ; un mock ne mesure jamais la qualité d'un LLM.
