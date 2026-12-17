# RCS-85 — Synthèse TP05 (coût, émissions, risques, décision)

> Décision : **À TESTER**. Source prospective par cas : `experiments/results/tp05_mesures.csv` (0 ligne(s), SHA-256 `9e13efd684d5…`). Aucune valeur n'est inventée.

## Coût par tâche réussie et source

| Stratégie | Cas | Succès | Coût variable (€) | Coût alloué (€) | Coût/succès (€) | Statut | Source / date |
|---|---:|---:|---:|---:|---:|---|---|
| mono-A | 0 | ND | ND | ND | ND | ND | ND / ND |
| mono-B | 0 | ND | ND | ND | ND | ND | ND / ND |
| V2 | 0 | ND | ND | ND | ND | ND | ND / ND |

## Empreinte Green : état et périmètre

| Stratégie | Énergie (kWh) | CO₂e (kg) | Statut | Frontière |
|---|---:|---:|---|---|
| mono-A | ND | ND | ND | ND |
| mono-B | ND | ND | ND | ND |
| V2 | ND | ND | ND | ND |

API distante non instrumentée par CodeCarbon local ; aucune valeur n'est mise à zéro.

## Résultats exploratoires historiques RCS-82 (agrégats distincts)

Source : `experiments/results/rcs82_tp05_mesures.csv` (11 agrégats, SHA-256 `5dbd200cab3b7a4c9b469791b35ed2201f84662b9ba915cf503bac0c0e0c792b`).
Les réponses positives sont des proxies automatiques, pas des succès métier humains. Les variantes réutilisent des cas : leurs dénominateurs ne sont pas additionnés.

| Source / variante | Stratégie | Cas | Proxy + | PASS humain | p95 (ms) | Énergie (kWh) | CO₂e (g) | Électricité (€) | €/proxy + | Coût complet (€) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| tp04_local / default | b0_extractive | 10 | 6 | ND | 5.8 | 0.000000 | 0.000 | 0.000000 | 0.000000 | ND |
| tp04_local / default | cascade | 10 | 7 | ND | 23387.1 | 0.001154 | 0.065 | 0.000288 | 0.000041 | ND |
| tp04_local / default | mono_a | 10 | 6 | ND | 11817.1 | 0.000868 | 0.049 | 0.000217 | 0.000036 | ND |
| tp04_local / default | mono_b | 10 | 4 | ND | 11705.2 | 0.000465 | 0.026 | 0.000116 | 0.000029 | ND |
| tp04_local / default | routing | 10 | 7 | ND | 33544.4 | 0.001321 | 0.074 | 0.000330 | 0.000047 | ND |
| tp04_local / noguards | cascade | 10 | 5 | ND | 37630.2 | 0.001346 | 0.075 | 0.000336 | 0.000067 | ND |
| tp04_local / noguards | mono_a | 10 | 5 | ND | 19909.8 | 0.001080 | 0.061 | 0.000270 | 0.000054 | ND |
| tp04_local / noguards | mono_b | 10 | 3 | ND | 28337.2 | 0.001047 | 0.059 | 0.000262 | 0.000087 | ND |
| tp04_local / route8w | routing | 10 | 4 | ND | 23115.6 | 0.000680 | 0.038 | 0.000170 | 0.000042 | ND |
| tp05_lever / tok60 | cascade | 10 | 4 | ND | 23615.6 | 0.001028 | 0.058 | 0.000257 | 0.000064 | ND |
| tp05_lever / tok60 | mono_b | 10 | 2 | ND | 17834.3 | 0.000680 | 0.038 | 0.000170 | 0.000085 | ND |

p95 historique par interpolation linéaire (non comparable directement au nearest rank RCS-81). Énergie/CO₂e estimés par CodeCarbon local ; tarif électrique hypothétique, ni facture ni coût complet. Les zéros sont les valeurs arrondies de la source, pas une preuve d'absence de consommation.

Ces agrégats permettent une comparaison exploratoire, mais ne justifient aucun GO : ni seuil ratifié, ni succès humain mesuré, ni coût complet.

## Risque résiduel

| Risque (personnes touchées) | Test / preuve | Source |
|---|---|---|
| Hallucination ou citation absente (technicien, sécurité du service) | ND | `docs/06_tp05_finops_green_ethique.md` |
| Injection indirecte de document (technicien, équipe sécurité) | ND | `docs/06_tp05_finops_green_ethique.md` |
| Données patient et droits (patients, établissement) | ND | `docs/06_tp05_finops_green_ethique.md` |
| Décision de maintenance autonome (technicien, personnes concernées) | ND | `docs/06_tp05_finops_green_ethique.md` |

Risque principal : **ND**. Un test `ND` signifie non exécuté, pas `PASS`.

## Décision et limites

**À TESTER** — relecteur : ND.

- Deux sources distinctes : mesures par cas prospectives et agrégats historiques RCS-82 ; aucune fusion des dénominateurs.
- Coût par succès ND si succès = 0, coût incomplet ou source absente (jamais 0 €).
- Statut énergie = le plus faible des statuts déclarés ; zéro n'est jamais substitué à ND.
- Les tests éthiques ND ne valident aucune conformité RGPD/AI Act.
- La synthèse ne peut pas émettre un GO : les cas, preuves éthiques, périmètres et ratification humaine doivent être vérifiés séparément.

## Fichiers versionnés et reproduction

- `docs/06_tp05_finops_green_ethique.md`
- `experiments/results/tp05_mesures.csv`
- `experiments/results/rcs82_tp05_mesures.csv`
- `docs/49_rcs85_synthese_tp05.md`
- `governance/rcs85/synthese.json`

```bash
python -m tools.rcs85_synthese_tp05 --write
python -m tools.rcs85_synthese_tp05 --reviewer <nom> --write
python -m tools.rcs85_synthese_tp05 --check
python -m unittest tests.test_rcs85_synthese_tp05 -v
```

Complète `docs/06_tp05_finops_green_ethique.md` (section 5) et `docs/05_tp04_benchmark.md`.
