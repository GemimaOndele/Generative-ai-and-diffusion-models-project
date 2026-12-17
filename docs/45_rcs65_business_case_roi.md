# RCS-65 — Business case ROI à trois scénarios

> Les trois scénarios sont des hypothèses pédagogiques de sensibilité RCS-90, non ratifiées : ni tarifs fournisseurs, ni dépenses, ni gains mesurés. Décision automatique : **À VALIDER**, revue humaine obligatoire.

## Formules vérifiables

- `cout_variable_mensuel` = volume * cout_variable_par_tache
- `cout_total_mensuel` = couts_fixes_non_inclus_API + cout_variable_mensuel
- `cout_total_annuel` = mise_en_place + horizon * cout_total_mensuel
- `benefice_annuel_brut_valorise` = volume * horizon * delta_taux_reussite * (gain_minutes/60) * cout_horaire_hypothetique
- `gain_net_annuel` = benefice_annuel_brut_valorise - cout_total_annuel
- `roi` = gain_net_annuel / cout_total_annuel (ND si dénominateur nul)
- `payback_mois` = mise_en_place / (benefice_mensuel - cout_total_mensuel) (ND si net mensuel <= 0)

Règles : EUR uniquement (aucune conversion implicite), `ND` plutôt que zéro. Pas de double comptage des postes déjà inclus dans le tarif API.

## Hypothèses et résultats

| ID | Hypothèse | Pessimiste | Central | Optimiste | Statut/source |
|---|---|---|---|---|---|
| H-01 | volume tâches / mois | 300.00 | 500.00 | 800.00 | hypothèse / Exercice de sensibilité RCS-90, valeurs de travail non ratifiées, ni tarif ni mesure |
| H-02 | delta taux de réussite (fraction) | 0.10 | 0.15 | 0.20 | hypothèse / Exercice de sensibilité RCS-90, valeurs de travail non ratifiées, ni tarif ni mesure |
| H-03 | gain de temps / tâche réussie (minutes) | 3.00 | 5.00 | 8.00 | hypothèse / Exercice de sensibilité RCS-90, valeurs de travail non ratifiées, ni tarif ni mesure |
| H-04 | coût horaire valorisé (EUR/h, hypothétique) | 30.00 | 30.00 | 30.00 | hypothèse / Exercice de sensibilité RCS-90, valeurs de travail non ratifiées, ni tarif ni mesure |
| H-05 | coût variable / tâche (EUR, hors postes déjà inclus dans l'API) | 0.08 | 0.06 | 0.04 | hypothèse / Exercice de sensibilité RCS-90, valeurs de travail non ratifiées, ni tarif ni mesure |
| H-06 | coûts fixes mensuels non inclus dans le tarif API (EUR) | 100.00 | 80.00 | 60.00 | hypothèse / Exercice de sensibilité RCS-90, valeurs de travail non ratifiées, ni tarif ni mesure |
| H-07 | mise en place initiale (EUR) | 600.00 | 600.00 | 600.00 | hypothèse / Exercice de sensibilité RCS-90, valeurs de travail non ratifiées, ni tarif ni mesure |
| H-08 | horizon (mois) | 12.00 | 12.00 | 12.00 | hypothèse / Exercice de sensibilité RCS-90, valeurs de travail non ratifiées, ni tarif ni mesure |
| H-09 | confirmation absence de double comptage API/infrastructure | 1.00 | 1.00 | 1.00 | hypothèse / Exercice de sensibilité RCS-90, valeurs de travail non ratifiées, ni tarif ni mesure |

| Résultat | Pessimiste | Central | Optimiste |
|---|---|---|---|
| cout_variable_mensuel_eur | 24.00 | 30.00 | 32.00 |
| cout_total_mensuel_eur | 124.00 | 110.00 | 92.00 |
| cout_total_annuel_eur | 2088.00 | 1920.00 | 1704.00 |
| benefice_annuel_brut_valorise_eur | 540.00 | 2250.00 | 7680.00 |
| gain_net_annuel_eur | -1548.00 | 330.00 | 5976.00 |
| roi | -0.74 | 0.17 | 3.51 |
| payback_mois | ND | 7.74 | 1.09 |

## Limites et décision

- Hypothèses pédagogiques chiffrées, non ratifiées : les volumes, gains de qualité, tarifs et effort réels restent à mesurer ou sourcer.
- Tant que les scénarios ne sont pas sourcés et relus, aucune projection n'est une mesure.
- Le temps étudiant est une valorisation hypothétique, pas une dépense facturée.
- Le double comptage infrastructure/tarif API doit être explicitement écarté.
- Décision automatique : **À VALIDER** ; relecteur : ND.

## Reproduction

```bash
python -m tools.rcs65_business_case --assumptions planning/rcs90_hypothetical_scenarios.json --write
python -m tools.rcs65_business_case --assumptions planning/rcs90_hypothetical_scenarios.json --check
python -m unittest tests.test_rcs65_business_case -v
```

Source des scénarios : `planning/rcs90_hypothetical_scenarios.json` (hypothèses existantes, 05/12). RCS-90 (`tools/rcs90_finops.py`, coûts complets) reste distinct des projections. RCS-82 (`experiments/results/rcs82_tp05_mesures.csv`) porte sur des réponses proxy positives, pas un coût par succès métier. ADR-002 : ne pas publier d'estimation comme mesure.
