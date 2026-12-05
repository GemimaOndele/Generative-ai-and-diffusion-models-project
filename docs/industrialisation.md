# RoboCare Sentinel — TP09 : industrialisation, monitoring et optimisation

**Référentiel du 05/12/2026 — préparation, non validation de readiness.** Source pédagogique : TP09 actualisé, ECE MSc2 Multi-LLM & Eco-Responsible AI, 5 décembre 2026, p.1–5 ; support Du POC à la production, 30/11, 24 slides ; cours Industrialisation et LLMOps du 05/12, 90 slides ; corrigé Kahoot, p.1–5. Le TP09 conserve les jalons J1/J2 et le dépôt unique. Les supports pédagogiques ne sont pas redistribués dans Git.

## 1. Audit et preuves (TP09 p.2)
| Acquis | Référence | État au 05/12 |
|---|---|---|
| C1/C2 cadrage/ROI | docs/52_rcs26_27_29_data_feasibility.md ; docs/45_rcs65_business_case_roi.md | Disponible pour revue ; hypothèses métier à valider |
| C3/J1 | docs/03_preuve_technique.md ; docs/58_rcs70_ci_execution_evidence.md ; runs 45890937918 et 47522571841 | Rejeux DDPM synthétiques réels, RCS-70 terminé ; campagne prospective et intégration J1 à compléter |
| C4/J2 | docs/55_rcs74_81_prospective_workload.md ; planning/rcs81_prospective_candidate.json ; PR #50–52 | Workload candidat, historique exploratoire ; gel et comparaison réelle à compléter |
| C5 FinOps/Green | docs/53_rcs_readiness_and_individual_evidence.md ; RCS-82/83/90 | Estimations historiques rapportées ; coûts complets et provenance à compléter |
| C6 traces et panne | docs/42_rcs78_projection_securisee.md ; RCS-89 | Contrats et projection ; trace réelle de bout en bout, alerte et reprise à compléter |
| TP08 | docs/deployment_decision.md ; docs/incident_runbook.md ; #55 | Health/readiness en mode désactivé testés, NO-GO inférence ; charge et reprise du moteur bloquées |
| MVP local | docs/57_rcs_demo_api_and_operational_decisions.md ; PR #53 ; run 47522571829 | API et parcours fictifs testés, persistance du nouveau workflow et relance par autre membre à compléter |
| SQL V1 | PR #19 intégrée ; PR #18/#54 ouvertes | SQLite canonique ; MLD réel et migration additive à relire |

Trois priorités proposées : (1) Ayoub/Elias : relance, versionnement et instrumentation d'une requête réelle ; (2) Omar/Ayoub : baseline de charge, incident, alerte, reprise et rollback ; (3) Elias/Omar/Aminata : optimisation comparée et non-régression sur le workload gelé ; Gémima consolide critères, tableaux et preuves RCS-38/78/81/90/95. Les affectations Jira restent inchangées.

## 2. Dimensionnement (p.2)
Scénario pédagogique obligatoire : 1 000 utilisateurs actifs/jour × 10 requêtes = 10 000/jour, 300 000/mois (30 j), 2 000 pendant une heure de pointe, soit 0,556 req/s en moyenne sur cette heure (pas un maximum instantané). Débit moyen journalier ≈ 0,116 req/s. Ce n'est pas le trafic constaté du parc. Ne pas confondre flux de télémétrie et demandes LLM.
Scénario métier candidat : 100 équipements × 1 mesure/min × 1 440 min = 144 000 mesures/jour, 4 320 000/mois et 1,67 mesure/s en moyenne ; exemple hypothétique distinct des requêtes utilisateurs, à ajuster aux fréquences réelles et criticités. Aucune hypothèse de trafic médical n'est une mesure.
API distante : budget mensuel estimé = 300 000 × (tokens entrée moyens × tarif entrée + tokens sortie moyens × tarif sortie)/1 000 000, en EUR si tarifs EUR/million de tokens, plus retrieval/outils/infra, en comptant les appels multiples par tâche. Tarifs datés, quotas, tokens et nombre réel d'appels ND ; budget chiffré ND, aucun achat.
Self-hosting : mémoire poids ≈ N × octets/paramètre ; exemple 7B INT4 ≈ 3,5 Go, FP16 ≈ 14 Go, poids seuls. Ajouter KV cache, runtime et marge ; KV cache ≈ 2 × couches × têtes KV × dimension tête × contexte × octets × séquences. Mesurer capacité CPU/RAM, concurrence et temps de file. Goulots candidats : génération CPU et mémoire/KV cache ; stockage/retrieval et file/ingestion sont également à instrumenter. Aucune capacité réelle déduite d'un exemple.

## 3. Architecture, lancement, versionnement et rollback (p.2)
Voir docs/59_rcs43_architecture_as_built_target.md et docs/deployment_decision.md. Séparer chemin critique d'alerting (validation, règles, événements, notification) du chemin IA documentaire (RAG, orchestrateur, moteur). Ne jamais attendre le LLM pour signaler un seuil critique. L'outil académique ne remplace aucun dispositif d'alarme certifié ni une décision médicale.
Front → API/contrôles serveur → backend métier et stockage SQLite V1 → services J1 et J2 isolés. Collecte : latence/erreurs à l'API, étapes retrieval/modèle, tokens/coût aux appels, ressources/attente au moteur, état qualité et alertes à l'ingestion. PostgreSQL/objet/Parquet cible distincte, non migration attestée. Local CPU prioritaire conditionnel ; pas de GPU/cloud imposé.
Version stable candidate de référence : main a660eace7e800e94cfabc73095828bc21d7d7236 ; version candidate inspectée avant ce document : PR #53 779852dbe9bd0ae8e7e5b1e2093be4812a7c6add. Vérifier SHAs au moment des essais. Figer dépendances, code, modèles/empreintes, prompt, RAG, routing, seuils et corpus. .env.example sans secrets ; preuve de relance par autre membre et requête métier/persistance attendues. Équivalent Compose autorisé par le TP.
Stratégie proposée : blue/green local avec deux répertoires de versions et bascule explicite du service de démo sur le port convenu, jamais sur une plateforme tierce. Ce choix facilite le retour rapide et évite un déploiement public ; gérer compatibilité des données, sauvegarde et restauration avant migration. Tester stable → candidate → stable, avec même smoke métier et preuve datée. Rollback non exécuté ; ne pas le confondre avec redémarrage du moteur RCS-94.

## 4. Observabilité et SLO (p.3)
Tracer request_id/trace_id, UTC, statut, durée totale, retrieval, LLM/outils si présents, modèle/version/fournisseur, version prompt/config, tokens entrée/sortie, coût estimé ou ND, erreur et fallback explicite. Aucun prompt brut, réponse brute, secret ni donnée patient. Dashboard dynamique sur JSONL/SQLite de la stack existante. Distinguer succès HTTP et succès métier, ND et 0, mesure et estimation. P50/P95, P99 seulement si volume approprié, TTFT/TPOT si streaming instrumentable ; req/s, erreurs, timeouts, fallback, coût/succès, répartition modèle, CPU/RAM ou quotas/429/attente, score gelé/RAG retrieval/fidélité. Couverture et fraîcheur des données du parc, taux de rejets et états vert/orange/rouge/gris ; gris n'est pas normal.
SLO candidats à ratifier AVANT essais :
| SLI | Objectif académique proposé | Fenêtre/volume | Action |
|---|---|---|---|
| Succès métier J2 | ≥ 95 % sur les requêtes évaluables ; aucun refus obligatoire manqué dans les cas de sécurité | 20 requêtes par palier et 10 cas gelés ; résultats séparés | Bloquer promotion si seuil non tenu ; revue humaine |
| P95 alerting | ≤ 1 s après réception d'une donnée valide (hors réseau capteur) | 20 événements synthétiques par palier ; p95 indicatif | Alerter/diagnostiquer file, stockage et traitement |
| P95 assistance J2 | ≤ 8 s, à confirmer selon matériel | 20 requêtes/palier ; p95 indicatif | Alerte latence, réduire charge ou refuser explicitement |
| Disponibilité / erreurs | 0 réponse PASS si backend indisponible ; readiness 503 et refus explicite pendant incident | scénario contrôlé avant/pendant/après | Alerte horodatée à l'échec, résolution au rétablissement |
SLA non requis ; aucun engagement clinique. Pour SLO de succès 95 %, error budget théorique 5 % sur fenêtre ; pour 99 %, 1 %. Les seuils de coûts dépendent du budget validé. Au moins une alerte automatique réellement déclenchée et résolue doit être démontrée, pas seulement une règle écrite.

## 5. Baseline, charge, incident, optimisation (p.4)
Figer le jeu TP06 (>=10 cas) et modèles B0 mono-A, B1 mono-B si accessible, V2, versions, matériel, concurrence et seuils avant mesure. Ne pas mélanger le jeu historique et les candidats prospectifs. Réutiliser TP08 si comparable, sinon protocole candidat 20 req/palier, concurrence 1 puis 5 si supportable et autorisée. Mesurer req/s, P50/P95, erreurs, succès, coût, saturation. Ne pas tester une infrastructure tierce sans autorisation.
Incident : propre moteur seulement ; timeout borné, readiness, refus/fallback évalué, alerte réellement déclenchée, reprise vérifiée. Le test désactivé #55 n'est pas un arrêt/reprise réel.
Optimisation candidate : choisir le levier après constat du goulot. Priorité conditionnelle : réduction du contexte RAG/top-k si tokens excessifs ; sinon cache exact sur corpus fictif autorisé, clé comprenant modèle/prompt/configuration/corpus/périmètre d'accès, invalidation versionnée, aucun partage inter-utilisateurs. Mesurer froid/chaud et hit rate. Une seule variable principale modifiée ; conserver le même workload, modèle et matériel ; rejouer non-régression. Routing, quantification et batching sont alternatives à justifier, pas obligations cumulatives. Aucun fine-tuning requis par TP09.
| Indicateur | Avant | Après | Gain / décision |
|---|---|---|---|
| Qualité métier et refus | ND | ND | Seuil/non-régression à fixer avant essai |
| P95, débit, succès | ND | ND | Mesures comparables nécessaires |
| Tokens et coût/succès | ND | ND | Coût complet connu et succès >0 requis |
| Énergie/CO2e | ND | ND | Mesure/estimation avec frontière et intensité carbone sourcée |
Gain relatif pour indicateur à réduire : (avant-après)/avant × 100 si avant>0. Résultat négatif documenté recevable. Ne pas remplacer un résultat manquant par une simulation.

## 6. Production Readiness Checklist (p.5)
| Critère | Seuil candidat | Résultat et provenance | Fenêtre | Statut/action |
|---|---|---|---|---|
| Qualité | seuil §4, aucune régression de sécurité | ND | >=10 cas gelés | Bloqué : gel et évaluation |
| Latence/charge | §4, deux paliers | ND | 20/palier proposé | À compléter : charge réelle |
| Fiabilité/reprise | panne détectée et reprise vérifiée | mode désactivé testé, pas de reprise réelle | test #55 | À compléter : incident réel |
| Coût/Green | coût/succès et budget sourcés | ND ; historique estimé distinct | même workload | À compléter : mesures |
| Observabilité | dashboard dynamique + trace + alerte/résolution | contrats disponibles, preuve complète ND | requête réelle + incident | À compléter |
| Livraison/sécurité | relance tierce, CI, versions, secrets, rollback | 27 CI réussies sur 779852d ; rollback ND | run et SHA | À compléter : relance/rollback |
**Décision provisoire : NO-GO pour l'inférence réelle dans l'environnement non prêt ; aucune autorisation de production hospitalière.** GO éventuel uniquement pour scénario local académique vérifié après satisfaction des critères. Trois actions restantes prioritaires : instrumenter et lancer le service réel autorisé ; mesurer charge/incident/rollback ; optimiser et mesurer à qualité contrôlée. Mini-runbook : readiness 503 → vérifier trace et état moteur → refuser et diagnostiquer → relancer propre dépendance → readiness 200 + nouveau smoke autorisé. Voir docs/incident_runbook.md.

Démonstration TP09 : 5 minutes par groupe (distincte du format de soutenance finale à confirmer) : requête/trace, dashboard qui évolue, alerte/reprise, avant/après et non-régression, décision et limite. Chaque membre explique sa contribution. Le retour oral du professeur privilégie les enjeux de latence, disponibilité et valeur métier ; prévision de panne/RUL reste bonus, non démontrable sans séries temporelles datées et labels adaptés.

## 7. Correspondance Jira — ne pas modifier rétroactivement les critères déjà validés
RCS-43/91 architecture et lancement ; RCS-87 versionnement (acquis à réutiliser), RCS-46/48 CI/branches (acquis) ; RCS-38/78/86/89 instrumentation, dashboard et alertes ; RCS-66/84/88 sécurité/qualité ; RCS-60/74/81 gel ; RCS-61/64/77/79/82/83/85 benchmark et optimisation ; RCS-92/93/94 inférence, charge, incident ; RCS-90/95 coût et décision ; RCS-68 démonstration ; RCS-49/50/54 persistance et parcours. Suivre les nouvelles preuves de rollback et avant/après dans RCS-95 et les tickets ouverts correspondants ; si leur périmètre est insuffisant, décider explicitement d'une extension TP09 après revue du backlog. Aucun ticket clos n'est rouvert automatiquement.

Références : TP09 p.1–5 ; cours 05/12 slides 6–27 (LLMOps), 28–39 (sécurité), 40–51 (évaluation), 53–68 (adaptation), 69–81 (optimisation), 89 (TP09). Le Kahoot, Q10, Q14–20, rappelle le coût par succès, l'énergie non mesurée, la confidentialité et la non-régression.


## 8. Incrément plateforme et preuves exécutées le 05/12

La plateforme locale de démonstration dispose désormais d'une persistance optionnelle **dans une base SQLite synthétique distincte** de la base AI4I V1, avec transactions et journal append-only. Lancer `PYTHONPATH=src python -m rcs.demo_api --state-dir /chemin/prive/rcs-demo` (PowerShell : `$env:PYTHONPATH="src"; python -m rcs.demo_api --state-dir "$env:LOCALAPPDATA/rcs-demo"`). Utiliser un dossier dédié hors Git ; jamais une base hospitalière. Les jetons restent temporaires à chaque démarrage ; aucune authentification institutionnelle ni accès public.

- `/healthz` et `/readyz` contrôlent le processus et l'accès à la table d'audit du workflow ; readiness ne contrôle pas un LLM.
- `/api/monitoring` réservé à l'administrateur IT et au responsable biomédical du périmètre fictif : fenêtre maximale de 100 requêtes, P50/P95 du traitement API côté serveur, statuts, erreurs, request_id et lien avec la trace métier. Pas de corps, jetons, identité, URL libre ni données patient. La fenêtre est en mémoire, réinitialisée au redémarrage.
- Règle de disponibilité : ouverture automatique après 3 sondes readiness consécutives en échec, résolution au premier 200 suivant. L'interface permet une sonde et l'actualisation manuelle du dashboard. L'alerte est indépendante du LLM. Ce n'est pas un système de surveillance clinique ni un dispositif d'alerte de production.
- [Run 47546598190](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47546598190) au SHA c46c7e2 : 28 tests dédiés réussis, dont persistance après réouverture, deux transitions concurrentes (une seule validée), protection audit, refus DB étrangère, HTTP réel avec fichier de test temporairement indisponible, 3×503, OPEN, restauration, 200, RESOLVED et conservation de l'événement. Cette expérience concerne le stockage local du workflow, pas un moteur LLM. Aucune panne sur système hospitalier.
- [Run 47546782095](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47546782095) sur 372ed102b0b2eb0acc85675ae2269a226abfb732 : même suite + charge HTTP de l'API métier `/api/tasks`, 2 warmups exclus, 20 requêtes/palier ; serveur WSGI mono-thread, Python 3.12.16, SQLite 3.46.1. Résultats effectivement mesurés :

| Concurrence | Succès contrat | Erreurs HTTP | P50 client ms | P95 client ms | Débit req/s |
|---:|---:|---:|---:|---:|---:|
| 1 | 20/20 | 0 | 1,105 | 1,181 | 870,407 |
| 5 | 20/20 | 0 | 4,631 | 5,185 | 962,545 |

JSON : `evidence/tp09_business_api_load_47546782095.json`. La latence client englobe connexion HTTP, attente et réponse ; la latence du dashboard est côté serveur, ne pas les confondre. Le p95 augmente sous concurrence ; le petit N et l'environnement CI limitent l'interprétation. Ce test n'évalue ni l'ingestion télémétrique ni le chemin d'alerting de parc ni la capacité réelle d'une architecture distribuée. Aucun coût/énergie mesuré. Les résultats constituent une première baseline locale indépendante des modèles, pas le benchmark Multi-LLM. RCS-93 doit encore exécuter deux paliers sur la véritable inférence autorisée, RCS-94 la panne/reprise du moteur, RCS-95 le rollback et l'optimisation avant/après sans régression de qualité. Recette visuelle, intégration #32/#53 et revue indépendante restent requises.

MCD/MLD : #18 au SHA 5379246, export JMerise réellement déposé (SQL MySQL tronqué après six tables, captures pour compléter). Section 8 de docs/25b comparée au SQL canonique. Les 27 workflows sont réussis. #54 actualisée pour référencer ces preuves, 25 workflows verts au SHA 3ce39db ; migration 002 intacte et revue indépendante Elias/Aminata attendue.

## 9. Recette navigateur et rollback de version — preuves du 05/12

[Run 47550905648](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47550905648) sur `564c6f1645eb62f3fb60209f237afe015d050f4d` : 28/28 workflows verts. Chromium automatisé, 8 transitions métier, 7 captures (opérateur, technicien/qualité, intervention, finance, monitoring, alerte, reprise). Artifact visual 15944949554. La validation UX indépendante de #32 et #53 reste requise. L'interface est un MVP local, pas une plateforme médicale de production.

Rollback réellement exécuté par `scripts/demo_platform_rollback.py` : version de référence PR #53 d04129f → candidate 51649e0 → retour d04129f. Health/readiness 200 à chacune des trois étapes ; dossier reported → qualified → qualified, même schéma SQLite synthétique ; anciennes sessions refusées aux relances. Temps jusqu'à readiness (inclut polling) 102,467 / 101,859 / 102,632 ms ; pas un SLA. Artifact rollback 15945044622. JSON extrait des logs : `evidence/tp09_visual_rollback_47550905648.json`. Ce test utilise deux versions précédemment testées de la PR, pas une release main de production ; aucun changement de schéma, aucun LLM. Le rollback du moteur, l'inférence réelle et l'optimisation J2 restent distincts. Aucune clôture de ticket sans revue requise.

## 10. Console GitHub Pages unifiée — 05/12

PR #57 vers gh-pages, SHA 0ac437f4e555333492c31118bc78343ed46ff74b : dix modules, neuf profils, huit équipements fictifs, classification vert/orange/rouge/gris, flux synthétique, son local, capture schématique et journal texte, parcours intervention et remplacement/devis, assistant documentaire déterministe avec sources et refus, modèles/datasets, LLMOps, FinOps, administration. L'interface ne se connecte ni au backend local ni à un LLM, aucune donnée réelle. Les résultats DDPM et API sont historiques et identifiés comme tels. La matrice familles critiques décrit les données nécessaires, pas des modèles validés par appareil. [Run 47553958441](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47553958441) PASS : 6 tests, 8 transitions, 11 captures, 0 erreur navigateur, 0 requête externe, mobile contrôlé. Rapport evidence/tp09_pages_platform_47553958441.json. Le premier échec provenait du runner Ubuntu 26.04 incompatible ; Ubuntu 24.04 fixé. Un débordement mobile a ensuite été corrigé puis revalidé. Revue indépendante et publication encore requises ; conserver les quatre vues historiques et la source unique gh-pages. Les tests de la console ne valent ni recette humaine de #32 ni validation scientifique de J1/J2.
