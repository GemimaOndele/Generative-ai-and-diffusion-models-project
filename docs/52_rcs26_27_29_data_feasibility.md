# RCS-26 / RCS-27 / RCS-29 — données, faisabilité et note de cadrage C2

**05/12/2026 — proposition documentaire pour revue.** Sources internes : catalogue V11, onglet « Sources 24-11b » (46 entrées), CDC V1.5 et bibliothèque V3.8 de l'archive OneDrive reçue le 05/12 ; TP08 ECE du 23/11. L'archive contient un catalogue et des références, pas les fichiers de mesures brutes de toutes les sources. Aucune autorisation hospitalière obtenue n'est présumée.

## RCS-26 — scénarios d'accès et de repli

| Scénario | Interlocuteur à solliciter par canal autorisé | Conditions avant collecte | État |
|---|---|---|---|
| A — logs d'équipements hospitaliers | Service biomédical / référent SI / DPO de l'établissement | Accord écrit, finalité, périmètre, données techniques minimisées, anonymisation contrôlée, licence/durée, export isolé et revue éthique | Candidat, aucune demande ou autorisation attestée |
| B — banc d'essai fabricant | Référent technique / R&D / responsable données | Accord de réutilisation, modèle et configuration, normal/anormal, vérité terrain, horodatage et protocole, pas de données patient | Candidat, aucune livraison attestée |
| C — sources ouvertes médicales | Responsables des jeux publics (MAUDE, rappels, AccessGUDID, fantômes et bancs référencés) | Auditer chaque licence, contenu, identifiants, représentativité et modalité ; signalements ≠ capteurs et métadonnées ≠ télémétrie | Références, ingestion non attestée |
| D — proxy industriel | AI4I S04, MIMII DUE S05 | Séparer industriels synthétiques/acoustiques des dispositifs médicaux ; droits, labels, splits et provenance | S04 : pipeline SQLite POC démontré ; S05 : référence à auditer |
| E — simulation locale | Fixtures fictives explicites | Pas de patient, pas de conclusions cliniques, aucune commande | Démo uniquement |

Checklist avant acceptation d'un jeu : source/licence/version, accord d'accès et de publication, famille/modèle, modalité, unités, volume, normal/anormal et source des labels, temps réel ou absent, qualité/doublons, confidentialité, hash brut et split indépendant. Refuser si droits/risque non résolus ; journaliser ND, non une autorisation implicite. Ne contacter aucun établissement sans mandat de l'équipe.

## RCS-27 — arbitrage de faisabilité proposé
- **GO limité au POC industriel non médical S04** : pipeline SQLite existant ; aucun résultat clinique, UDI n'est pas le temps. J1 confirmatoire reste dépendant du gel RCS-69 et du protocole indépendant.
- **A_TESTER** : sources documentaires S01/S02, métadonnées S03, S05 acoustique et candidats D21–D34 selon droits, contenu et modalités ; sélectionner chaque famille uniquement après audit. Les recherches MAUDE M01–M10 ne sont pas dix jeux déjà collectés ; les hubs P21–P23 ne sont pas des datasets acquis.
- **NO-GO biomédical réel / clinique** si aucune preuve représentative et autorisée. Plan de repli : démo fictive et proxy explicite ; ne pas substituer une simulation à l'inférence réelle TP08. Décision de l'équipe et revue Ayoub attendues. J2 : assistant documentaire avec citations, abstention et validation humaine, pas diagnostic.

## RCS-29 — note de synthèse C2 (version de travail)
### AS IS / problème
Le service biomédical maintient un parc hétérogène. Hypothèses à vérifier avec un interlocuteur habilité : réception d'un signal, recherche de l'historique et des notices, qualification par un technicien, décision de surveillance/intervention, clôture et traçabilité. Des données absentes ou contradictoires peuvent entraîner des investigations supplémentaires. Aucun taux de panne, coût réel, temps de traitement ou entretien terrain n'est attesté.

### Alternatives
Statu quo : revue humaine, faible coût d'intégration mais disponibilité des données variable. Règles/ML : baseline explicable sur mesures autorisées, seuils et faux positifs à contrôler. Diffusion J1 : preuve de reconstruction/détection comparative si jeu adapté ; mêmes splits et labels, seed, métrique et limites. Multi-LLM J2 : orchestration documentaire avec baseline mono, citations, contrôles et refus. Comparer les solutions indépendamment, sans prétendre que le LLM prédit à lui seul une panne.

### TO BE / architecture
```mermaid
flowchart LR
 A[Sources autorisées] --> B[Bronze brut + provenance]
 B --> C[Silver validation / quarantaine]
 C --> D[Gold jeux et agrégats versionnés]
 D --> E[J1 baseline et diffusion]
 D --> F[J2 retrieval et Multi-LLM]
 E --> G[Monitoring et alerte candidate]
 F --> G
 G --> H[Technicien : décision humaine]
 H --> I[Intervention et historique]
 I --> J[Audit, coûts et amélioration]
```
POC SQLite et données industrielles distincts de cible PostgreSQL/JSONB, stockage objet et Parquet. FastAPI/Compose et réseau privé pour TP08 ; option A locale prioritaire à évaluer, B GPU autorisé optionnel, C sans inférence = NO-GO technique. V2 ne remplace pas V1 sans migration testée. Voir docs/43_revue_pedagogique_tp08_architectures.md. Les flux détaillés AS IS / TO BE restent à valider avec Aminata.

### Trois scénarios financiers
Utiliser le modèle RCS-65 intégré et les registres RCS-90. Pour chaque scénario prudent/central/optimiste, saisir volume mensuel, delta de réussite, minutes économisées, valorisation horaire hypothétique, coût variable par tâche, coûts fixes, mise en place, horizon et sources. Tous ND tant que non documentés. Bénéfice = volume x horizon x delta réussite x gain minutes/60 x taux horaire ; ROI = (bénéfice - coût complet) / coût complet si positif et documenté. Pas de prix hospitalier inventé ; aucune décision économique fondée sur ND. Voir docs/45_rcs65_business_case_roi.md et docs/15_rcs90_budget_execution.md.

### Risques et critères de passage
Données non représentatives ou non autorisées, fuite de test, hallucination, fausse alerte, accès réseau, coûts cachés, disponibilité. Mesures : refus, sources vérifiées, séparation des splits, approbation humaine, confidentialité, preuve des tests, contrôle de coûts. RCS-26/27 à relire avant décision ; RCS-29 doit encore être mis en forme 3–5 pages et relié au README après revue Omar. 
