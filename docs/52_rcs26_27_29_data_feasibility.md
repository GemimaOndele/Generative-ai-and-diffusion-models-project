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
Données non représentatives ou non autorisées, fuite de test, hallucination, fausse alerte, accès réseau, coûts cachés, disponibilité. Mesures : refus, sources vérifiées, séparation des splits, approbation humaine, confidentialité, preuve des tests, contrôle de coûts. RCS-26/27 à relire avant décision ; RCS-29 est mis en forme sur quatre pages dans le dossier documentaire OneDrive (01_Bibliotheque/RCS-29_Note_C2_2026-12-05.docx et PDF) ; le README relie cette synthèse et les hypothèses financières. La revue Omar reste requise. 

## Vérification de provenance S04 — 05/12/2026

Source primaire : [UCI Machine Learning Repository, AI4I 2020 Predictive Maintenance Dataset](https://archive.ics.uci.edu/dataset/601/ai4i), DOI [10.24432/C5HS5C](https://doi.org/10.24432/C5HS5C), attribution Matzka (2020), licence CC BY 4.0 déclarée par UCI. Catalogue consulté le 05/12/2026 : 10 000 lignes synthétiques de maintenance industrielle, variables de température, vitesse, couple et usure, étiquette de défaillance et modes de défaillance. Pas de mesure biomédicale, de timestamp d'événement exploitable ni de vérité terrain hospitalière. UDI est un identifiant. Ne pas traiter les indicateurs de mode de panne comme variables d'entrée prédictives si cela crée une fuite de cible. Conserver attribution, licence, modifications et empreinte du fichier réellement utilisé ; le catalogue public ne prouve pas l'empreinte locale ou le split indépendant. Aucun autre dataset n'est acquis par cette vérification.

Décision de coordination proposée à la revue RCS-27 : conserver S04 pour la preuve tabulaire V1 et les fixtures mathématiques originales pour la preuve J1 synthétique séparée ; corpus documentaire fictif distinct pour J2. Pas de nouveau téléchargement, de transfert de données ni de budget engagé. Les scénarios A/B restent bloqués sans accord ; repli E fictif. Cette décision n'autorise ni résultat biomédical ni évaluation prospective avant gel.


## Acquisition d'images et vidéos d'équipements — preuve du 05/12/2026

Deux médias de documentation biomédicale publics ont été acquis dans un répertoire temporaire privé du runner GitHub, sans patient ni flux hospitalier revendiqué, au SHA 40198424e3eb631641ded596a549f967c30da4cd ; [recette 47570515158 réussie](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47570515158). Les tailles et SHA-1 publiés par Commons sont vérifiés avant stockage ; le script calcule aussi SHA-256. Les fichiers bruts ne sont pas conservés dans le dépôt ; le manifeste et la preuve permettent une acquisition reproductible.

| ID | Source / attribution | Volume | Décision |
|---|---|---:|---|
| CT-IMG-01 | [Ct-internals.jpg](https://commons.wikimedia.org/wiki/File:Ct-internals.jpg), ChumpusRex, import Commons par Bjecas | 105 351 octets, 681 × 674 px | Aperçu inspecté, appareil et annotations ; pas de personne visible ; documentation seulement |
| CT-VID-01 | [CT-Rotation.ogv](https://commons.wikimedia.org/wiki/File:CT-Rotation.ogv), Hellerhoff avec R. Markwitz | 2 756 043 octets, 480 × 360 px, 90,44 s | Acquisition vérifiée ; revue visuelle et audio intégrale préalable à republication |

Licence CC BY-SA 3.0 des deux fichiers, avec attribution et indication des adaptations le cas échéant : https://creativecommons.org/licenses/by-sa/3.0/. Aucun lien avec les machines fictives du parc, aucun label de panne ni droit implicite sur des données de santé. L'échantillon ne constitue ni dataset d'apprentissage validé ni preuve de détection. Aucune intégration brute dans Pages ou l'API : revue de contenu, de provenance et contrat d'ingestion avec Omar/Ayoub requis.

Reproduction : `python scripts/acquire_rcs26_equipment_media.py --out <répertoire-privé-hors-Git> --report <rapport-local.json>`. Références `planning/rcs26_equipment_media_candidates.json` et `planning/rcs26_equipment_media_evidence.json`. Le script n'accepte que les deux sources épinglées, sans redirection ni écrasement de fichier différent. La preuve concerne l'acquisition, pas une conservation pérenne des octets dans Git.

Décision RCS-27 : GO limité pour acquisition documentaire/revue ; NO-GO pour apprentissage sur ces deux médias, prédiction biomédicale ou déploiement clinique. La note C2 peut utiliser les trois scénarios hypothétiques de sensibilité RCS-90 en tant qu'exemples non ratifiés, distincts des comptes réels.
