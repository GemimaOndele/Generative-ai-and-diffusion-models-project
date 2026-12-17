# RCS-90 — Budget complet et temps humain : premier livrable exécutable

**Responsable proposé : Gémima · binôme Omar · relectrice Aminata · relais Elias.**  
**Statut : calculateur + tests prêts à relire.** Les registres comportent désormais des postes de collecte, avec montants et heures non renseignés (ND), sans dépenses ni heures fictives. Ceci ne clôt pas RCS-90 et ne prouve pas le ROI.

## Périmètre des coûts

- **Trésorerie réelle :** factures API, GPU/cloud, stockage, licences et services réellement payés (avec preuve, date et fournisseur).
- **Prévision :** enveloppes futures estimées, **jamais ajoutées** à la trésorerie réelle.
- **Temps :** heures de conception, coordination, expérimentation, tests, revue et supervision enregistrées séparément.
- **Valorisation humaine hypothétique :** heures multipliées par un taux *documenté comme hypothèse* ; ce n'est pas une facture, ne pas additionner automatiquement aux dépenses.
- **Double comptage :** une infrastructure déjà comprise dans le prix API est marquée `included_in_api=yes` et exclue du total.

Le coût complet d'une tâche réussie n'est comparable entre mono-A et V2 que si : même workload gelé, mêmes règles de réussite, coûts documentés/alloués au même périmètre, et nombre de succès connu. Le script produit **seulement un coût observé partiel** avec avertissement de couverture.

## Exécution locale dans Cursor, VS Code ou terminal

Après avoir récupéré la branche `feature/RCS-90-suivi-couts-complets` :

```bash
python -m unittest discover -s tests -p "test_rcs90_finops.py" -v
python -m tools.rcs90_finops --costs planning/rcs90_costs.csv --worklogs planning/rcs90_worklogs.csv
```

L'exécution sur les CSV vierges doit afficher `null` pour les montants et le temps non renseignés. C'est un **test de fonctionnement**, pas un chiffrage.

Après collecte réelle, utiliser des copies locales contrôlées des CSV et éventuellement :

```bash
python -m tools.rcs90_finops --costs planning/rcs90_costs.csv --worklogs planning/rcs90_worklogs.csv --successes 7 --success-source experiments/results/VALIDATED-RUN.csv
```

**Le nombre 7 est un exemple de commande et ne doit jamais être lancé comme résultat de RoboCare tant qu'il n'existe pas une vraie preuve.** Aucune donnée privée/secret ne doit être poussée sur le dépôt public. Si des montants sont confidentiels, utiliser uniquement des agrégats autorisés et stocker les factures hors GitHub.

## Structure des registres

`planning/rcs90_costs.csv` (10 postes à qualifier) : `entry_id,jira_ticket,category,cost_class,status,amount_eur,currency,included_in_api,source_ref,notes`.

`planning/rcs90_worklogs.csv` (20 lignes de collecte par rôle/activité) : `entry_id,jira_ticket,member,activity,status,hours,hypothetical_hourly_rate_eur,rate_source,notes`.

La bibliothèque V3.6 et le CDC V1.3 décrivent la gouvernance globale ; la PR #4 contient des registres de référence complémentaires. **Avant fusion**, aligner si nécessaire les champs des deux schémas pour éviter la duplication documentaire.

## À valider avec le groupe
1. Unité d'analyse et périodes, tâches J1/J2 et mode de répartition des coûts fixes.
2. Conditions d'accès aux factures/tarifs et confidentialité du temps humain.
3. Collecte minimale du budget avant chaque Sprint et revue après chaque Sprint.
4. Validation par Omar du calcul, Aminata de la lisibilité des hypothèses et de la cohérence métier.
5. Mesures réelles (encore manquantes), trois scénarios ROI et décision GO/NO-GO seulement après preuves.

**Sources de départ :** TP05 ECE (20/11/2026) ; rappel professeur versionnement/coût du cycle de vie ; tickets RCS-65, RCS-82, RCS-90.

## Vérification locale du 21 novembre 2026

Branche `feature/RCS-90-suivi-couts-complets`, référence initiale `c19eb4e`,
Windows / Python 3.12.2. Commandes réellement exécutées :

```bash
python -m unittest discover -s tests -v
python -m tools.rcs90_finops --costs planning/rcs90_costs.csv --worklogs planning/rcs90_worklogs.csv
```

Les 9 tests réussissent. Le calculateur retourne `preparatory`, 0 ligne de coût,
0 ligne de temps et `null` pour dépenses, prévisions, heures, valorisation et
coût par succès. Les registres demeurent vierges : aucun temps, coût ou nombre
de succès n'a été imputé. Le fonctionnement du calculateur est vérifié ; le
budget complet, les preuves de factures/temps et la validation collective restent
à fournir. Aucun changement du calcul n'a été nécessaire sur ce parcours.


RCS-90 est la référence exécutable coûts/temps ; les gabarits génériques #4 ne sont pas une comptabilité parallèle. Les entrées doivent être reliées aux tickets, avec sources et périmètre identiques aux succès ; les estimations électriques historiques #11/#26 ne sont pas des décaissements. Les coûts complets restent ND si les postes ou les preuves manquent.


## Mise à jour du 05/12 — registre exploitable

Les dix catégories de dépenses et vingt lignes de collecte par rôle/activité sont préremplies sans valeur numérique. Les exemples de coûts d'immobilisation/maintenance sont des hypothèses métier à isoler des décaissements projet ; ne pas sommer les options alternatives, les coûts indirects et les factures. Toutes les valeurs restent ND ; affecter les durées réelles aux tickets réellement traités avec la provenance. Les registres n'engagent aucun budget. La coordination a fourni la structure et les règles de collecte ; les déclarations individuelles et justificatifs financiers restent à obtenir, puis revue Aminata/Omar. L'exécution du calculateur sur ces lignes doit retourner des valeurs null, pas zéro.


## Modélisation de sensibilité — 05/12/2026

Le registre réel reste inchangé. Le contrôle Jira sur les 15 tickets de la coordination retourne 0 worklog par ticket ; cette absence ne signifie pas zéro heure travaillée. Aucun justificatif de décaissement complet n'est disponible ici.

Le fichier `planning/rcs90_hypothetical_scenarios.json` propose trois scénarios chiffrés de travail, non ratifiés et exclusivement hypothétiques. Il réutilise le calculateur RCS-65 sans modifier ses hypothèses officielles ND. L'horizon est de 12 mois, la mise en place de 600 EUR et la valorisation de 30 EUR/h dans les trois exemples. Ces valeurs sont des paramètres pédagogiques choisis pour tester la sensibilité, ni des devis ni des mesures du projet.

| Hypothèse | Pessimiste | Central | Optimiste |
|---|---:|---:|---:|
| Volume mensuel | 300 | 500 | 800 |
| Gain de taux de réussite (fraction) | 0,10 | 0,15 | 0,20 |
| Minutes gagnées par réussite incrémentale | 3 | 5 | 8 |
| Variable EUR/tâche | 0,08 | 0,06 | 0,04 |
| Fixe EUR/mois | 100 | 80 | 60 |
| Coût annuel projeté EUR | 2 088 | 1 920 | 1 704 |
| Bénéfice annuel valorisé EUR | 540 | 2 250 | 7 680 |
| Net économique projeté EUR | -1 548 | 330 | 5 976 |
| ROI projeté (arrondi) | -74 % | 17 % | 351 % |
| Retour sur mise initiale (mois) | ND | 7,74 | 1,09 |
| Seuil de volume mensuel (tâches) | 2 143 | 413 | 145 |

Le bénéfice n'est pas une économie encaissée : il valorise le gain de temps sur les réussites incrémentales et ne mesure aucune performance IA. Fixes et variables supposés disjoints dans cet exercice ; ventilation réelle des dix postes toujours à collecter. Le seuil de rentabilité tient compte de la mise initiale amortie sur 12 mois. Un gain marginal inférieur au coût variable rend le seuil ND.

```bash
python -m tools.rcs90_scenarios
python -m unittest discover -s tests -p "test_rcs90_scenarios.py" -v
```

Le rapport sépare explicitement `actual_ledgers` et `hypothetical_scenarios`; aucun montant hypothétique n'est réinjecté dans les registres et aucune décision financière automatique n'est prise. L'acceptation définitive exige les durées, tarifs, allocations, mesures de succès et validation Omar/Aminata. RCS-90 reste en cours tant que ces preuves font défaut.

## Contrôle de couverture — 12/12/2026

Le calculateur distingue désormais trois états : `preparatory` (aucun montant ni heure renseignés, même si les lignes sont préremplies), `forecast_only` (prévisions numériques uniquement) et `partial_observations` (au moins une valeur réelle renseignée). Une valeur réelle documentée de zéro est distincte d'une valeur inconnue `null`. La couverture précise les nombres de lignes de temps réelles, estimées et non renseignées. Trois tests de non-régression couvrent ces cas. Aucun nouveau chiffre n'a été ajouté aux registres.

### Matrice de collecte TP08 / RCS-90

| Poste | Unité de collecte | Preuve attendue | Attribution de coût |
|---|---|---|---|
| Calcul local / CPU / GPU | heures, kWh | durée, puissance mesurée/estimée, tarif daté | allocation au run ; éviter de compter deux fois énergie incluse dans l'API/cloud |
| Inférence API distante | requêtes, tokens entrants/sortants | relevé fournisseur, modèle, date et tarif | par run ; coûts absents ND |
| Serveur applicatif | instance-heures | plan, usage, facture ou preuve de gratuité bornée | fixe ou prorata ; séparé du GPU |
| PostgreSQL / stockage / sauvegardes | Go-mois, opérations, sauvegardes | métriques, plan et rétention | fixe + variable si non inclus |
| Réseau / observabilité / secrets | Go sortants, logs ingérés, services | plan, quotas, usage et date | postes distincts si non inclus |
| Temps équipe / exploitation | heures par ticket et activité | déclaration validée, sans donnée privée dans Git | heures séparées ; valorisation uniquement hypothétique |
| Immobilisation / intervention métier | heures d'arrêt, interventions | scénario métier autorisé et source | coût indirect séparé, jamais facture projet |

Pour comparer S1 démonstration, S2 préproduction et S3 charge/cible, relever séparément utilisateurs simultanés, tâches par mois, tokens moyens, heures de calcul, stockage et trafic. Région, SKU, quotas et durée des crédits doivent être datés pour chaque fournisseur étudié. Les paramètres et montants non observés restent ND. Coût par succès = décaissements observés attribués au même workload / nombre de succès validés, uniquement si ce nombre est strictement positif ; ne pas assimiler succès proxy et succès métier. Aucune ratification RCS-81/RCS-91 ni autorisation de dépense n'est déduite.


## Couverture des postes déjà inclus dans une facture API — 16/12/2026

Suite à la revue d'Omar sur #53, une ligne chiffrée `included_in_api=yes` contribue à l'état de couverture (`partial_observations` pour une preuve réelle, `forecast_only` pour une estimation), mais jamais aux sommes ni au coût par succès. Les compteurs `actual_cost_entries_excluded` et `estimated_cost_entries_excluded` distinguent ces deux cas. Un registre ne contenant que des montants exclus garde les totaux à `null`, pas à zéro : la facture principale manque ou doit être rapprochée. Les lignes sans montant restent inconnues. Trois tests fictifs couvrent ces cas ; aucun montant réel ajouté, aucune validation budgétaire ou dépense autorisée.
