# RCS-95 — TP08 : préparation du dossier de décision et des preuves

**Date : 04/12/2026. Statut : préparatoire, NON RATIFIÉ.** Responsable Jira : Gémima ; contributions : Omar (coûts/charge), Aminata (sécurité/UX), Elias (IA), Ayoub (exploitation). Référence du socle inspecté : `a660eace7e800e94cfabc73095828bc21d7d7236`. Ce document ne remplace ni `docs/deployment_decision.md` (RCS-91), ni la décision finale à compléter après RCS-92–94.

## 1. Périmètre et état des preuves

Maintenance assistée des équipements biomédicaux, sans commande de machine ni décision clinique. Aucune donnée patient, aucun secret ni prompt brut dans Git. AI4I est un substitut industriel non médical. L'orchestration de démonstration et la diffusion J1 restent des jalons distincts de l'inférence TP08.

Le contrôle du socle et des tickets au 04/12 ne montre pas de preuve TP08 intégrée d'inférence, de charge ou de reprise. Les documents déjà intégrés de RCS-79, RCS-89 et RCS-90 fournissent des garde-fous et des méthodes, pas des résultats TP08.

| Axe | Condition de passage | État au contrôle | Référence attendue |
|---|---|---|---|
| Fonctionnel | Inférence réellement exécutée sur modèle autorisé ; /healthz, /readyz, /v1/generate ; modèle/version, latence, trace_id et commande reproductible | ND, bloquant | RCS-92 ; evidence/smoke.json |
| Sécurité | Réseau privé, API loopback, secrets hors Git, droits modèle/données, traces minimisées, refus et validation humaine | Exigences documentées ; preuve de déploiement ND, bloquant | RCS-91/66/89 ; schéma et tests négatifs |
| Capacité | Hypothèse et seuils préalables, au moins deux paliers sur même service/charge | ND | RCS-93 ; outputs/load_*.csv/.json |
| Fiabilité | Arrêt du propre backend, contrôle readiness, redémarrage, nouvelle inférence, durée de reprise | ND | RCS-94 ; docs/incident_runbook.md |
| Économie | Dépenses, hypothèses, temps humain, couverture et coût par succès métier distingués | ND | RCS-90/82 ; preuves autorisées et registre |
| Revue | Preuves liées au commit et à la configuration, revue indépendante et ratification collective | ND | RCS-95 |

**Décision de préparation : NO-GO technique tant qu'aucune inférence réelle n'est attestée ; NO-GO sécurité si une fuite reste possible.** Ce n'est pas une décision collective finale ni une qualification clinique. La capacité, fiabilité et économie ne peuvent être déclarées validées sur données absentes. Une décision conditionnelle ne se discute qu'après preuve fonctionnelle et sécurité.

## 2. Arbitrage d'architecture à instruire avec Ayoub

| Parcours | Hypothèse et frontière | À vérifier avant exécution |
|---|---|---|
| A — local CPU (préférence pédagogique, non ratifiée) | Docker Compose, Ollama, FastAPI loopback, moteur réseau privé | Matériel disponible, licence/modèle, RAM, temps de réponse, autorisation et absence d'exposition publique |
| B — GPU distant (option) | VM NVIDIA autorisée, vLLM, tunnel SSH, aucun port d'inférence public | Budget explicite, droits et région/rétention, accès, arrêt des ressources, preuves de facturation |
| C — sans inférence | Tests préparatoires et blocage honnête | Expliquer la cause, ne pas transformer un mock en preuve, NO-GO technique |

Aucune ressource payante autorisée par ce document. L'architecture effective et le choix final sont à reporter dans RCS-91.

## 3. Protocole avant mesure et SLO proposés

À ratifier avant les essais et à référencer avec le commit/configuration. Ne pas modifier des seuils après observation pour obtenir un GO.

- Charge : paliers pédagogiques proposés 1 concurrent/12 requêtes et 3 concurrents/18 requêtes ; adapter au CPU autorisé avant mesure. Même modèle/version, prompts fictifs, paramètres et max_tokens. Consigner matériel, N, succès, erreurs, moyenne, p95 indicatif et débit ; petits échantillons insuffisants pour valider un SLO.
- Latence J2 : seuils d'attention > 8 s et critique > 20 s issus des propositions RCS-89 (fenêtre 15 min). Ne pas les présenter comme des SLO approuvés ; définir un objectif adapté au modèle et à l'environnement avant les mesures.
- Erreurs : seuils proposés RCS-89 > 2 % et > 5 % sur 15 min, minimum 20 requêtes. Les essais courts ne suffisent pas à confirmer ces seuils.
- Reprise : mesurer la durée entre interruption contrôlée et première inférence valide après retour à readiness. Objectif de reprise à ratifier avant test ; aucune durée inventée.
- Sécurité : aucune fuite de prompt, secret ou donnée non autorisée ; aucune commande de machine ; refus/attente si dégradation non maîtrisée. Test négatif sur service propre uniquement.

## 4. FinOps : règles et calculs à compléter

Réutiliser `planning/rcs90_costs.csv` et `planning/rcs90_worklogs.csv` ; pas de registre parallèle. Coûts réels documentés uniquement à partir de factures/justificatifs autorisés. Valorisation humaine séparée des décaissements. Les exemples pédagogiques API 150 EUR et GPU 120 EUR sont **hypothétiques** (écart arithmétique 30 EUR), non des tarifs ou factures du projet ; périmètre et workload identiques non démontrés. Ne pas en déduire un choix économique.

- Local : énergie mesurée ou estimée sur frontière documentée × prix kWh documenté ; amortissement/allocation du matériel, exploitation et stockage à distinguer.
- Cloud : GPU/VM (durée facturée × tarif), stockage, réseau et autres services non inclus. API : consommation facturée ou hypothèse de tokens × tarifs correspondants, en évitant les doubles comptes.
- Coût par succès métier = coût alloué au même workload / nombre de succès métier validés, seulement si le coût est documenté et le nombre de succès strictement positif. HTTP 200 ne vaut pas succès métier. Si périmètre incomplet ou preuve absente : ND.
- Énergie et CO2e : jamais déduites de la latence. CodeCarbon ne couvre que le calcul local ; pour API distante et hybride, appliquer les limites RCS-89. Pas de ROI sans hypothèses et preuves comparables.

## 5. Registre de remise des preuves (à compléter)

| Ticket | Pilote | Livrable attendu | Statut |
|---|---|---|---|
| RCS-91 | Ayoub | docs/deployment_decision.md et choix ratifié | À recevoir |
| RCS-92 | Elias | evidence/smoke.json, commandes, modèle/version, matériel | À recevoir |
| RCS-93 | Omar | outputs/load_*.csv/.json, hypothèse antérieure, résultats | À recevoir |
| RCS-94 | Ayoub | docs/incident_runbook.md, traces avant/pendant/après | À recevoir |
| RCS-95 | Gémima | Synthèse, README, hash Git et décision ratifiée | En préparation |
| Revue | Aminata / équipe | UX, risques, contrôle des critères et validation indépendante | À recevoir |

Pour chaque preuve : SHA du commit d'exécution, date UTC, environnement, modèle/version, configuration/empreinte, commande, résultat et limites, emplacement autorisé, auteur et relecteur. Aucun contenu sensible. Utiliser ND pour une valeur absente ; aucune preuve synthétique ne devient mesure réelle.

## 6. Reproduction et contrôle documentaire

Vérifier sur la branche de rôle avec `git diff --check` et `git diff main...HEAD -- docs/50_rcs95_tp08_decision_preparation.md`, puis la CI de la PR. Ces commandes sont des contrôles à exécuter ; aucune exécution du service n'est revendiquée. Références : `docs/43_revue_pedagogique_tp08_architectures.md`, `docs/15_rcs90_budget_execution.md`, `docs/41_rcs89_monitoring_traces_seuils.md`, `governance/rcs79/decision.json`, Jira RCS-91–95. Le sujet TP08 original ECE du 23/11/2026, p.1–6, a été retrouvé et consulté dans l'archive OneDrive du 05/12. Voir aussi docs/54_rcs_multiuser_architecture_value.md : soutenance le 18/12, contrôle des données, rôles, risques et choix d'architecture.

## 7. Dossier consolidé de décision — 05/12/2026

État actuel : **NO-GO technique pour l'inférence TP08 ; démonstration académique web/local disponible, distincte d'un GO production.** Décision de coordination fondée sur les preuves présentes, à ratifier collectivement.

| Axe | Preuve observée | Conclusion pour TP08 |
|---|---|---|
| Prototype public | PR #60 fusionnée (77d29b5efa69d9a1edca7aefdda45b8afaf99864), [HTTPS PASS](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47569701443) | Démonstration publique disponible ; simulation d'identité |
| MVP fonctionnel | PR #53, SHA c9c035569daed9f77bf5c9b246b05d316f80167c, CI 28/28, [recette Chromium](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47569271760) : 8 transitions, 15 captures, comptes invités et révocation, AI4I, deux WAV MIMII | Parcours métier local démontré ; pas d'inférence |
| Frontières de sécurité | API loopback, rôle côté serveur, sessions 30 min, invitation 10 min, intégrité des données, refus hors périmètre testés | Tests logiciels PASS ; IAM institutionnel, TLS et topologie cible non validés |
| Capacité | Benchmark local de stockage documenté dans docs/61, pas de test de charge moteur autorisé | ND RCS-93 |
| Fiabilité | Retour arrière du MVP testé dans la recette, refus de corruption | Reprise moteur et nouvelle inférence ND RCS-94 |
| Économie | Registres RCS-90, scénario de sensibilité séparé ; temps, factures complètes et succès métier ND | Coût complet/succès ND |
| Inférence | PR #55 et #56 en brouillon, contrats distincts et non fusionnés | NO-GO RCS-92 |
| Ratification | RCS-91 exige décision collective préalable ; revue indépendante PR #53 absente | Non ratifié |

La décision reste C en l'absence de preuve live et topologie approuvée. Préférence A à instruire, aucune activation, dépense ou exposition de service autorisée. Les mesures de la recette métier ne sont pas substituables à une mesure de charge LLM ou de qualité scientifique. Le prototype public et le MVP n'exposent aucun flux hospitalier.

**Actions de coordination restantes :** Ayoub remet la topologie validée (91) et le runbook exécuté (94), Elias consolide #55/#56 puis fournit la preuve d'inférence autorisée (92), Omar fournit les paliers de charge et le coût par succès (93/82), Aminata vérifie sécurité et UX ; Gémima consolide ces pièces, puis soumet la décision à ratification. Pas de reconstitution de résultats manquants.


## 06/12/2026 — Actualisation préparation préproduction

[Recette privée 47610662018](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47610662018) : trois tests de sécurité fonctionnelle, refus de démarrage sans approbation, construction et préparation Docker hors réseau. La topologie proposée est documentée dans deploy/private-preview/README.md. Pas de preuve de TLS public, hébergement, coût réel, charge LLM ou reprise moteur. RCS-91 reste en cours chez Ayoub et nécessite ratification ; aucune décision GO inférence ni dépense. Version stable Pages v7, MVP local et documentation existants préservés.

## 08/12/2026 — Réconciliation des preuves effectivement disponibles

Les sections antérieures constituent l'historique de préparation, non l'état courant. Référence de la préproduction : commit `dc719402d09cbd3db6ae0b9a0040b19abeea5a56`, PR #53 (non fusionnée). Render indique le déploiement `dep-dcbc2jgjo6nc73e4k740` LIVE depuis le 07/12 à 14:24 UTC. Ce contrôle du fournisseur ne remplace pas une nouvelle recette distante authentifiée ; stockage Free temporaire et aucune disponibilité clinique garantie.

| Axe | Preuve et portée au 08/12 | Décision restante |
|---|---|---|
| Fonctionnel | [Recette CPU/Chromium 47795707546](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47795707546) réussie au SHA dc71940 ; RCS-92 documente deux réponses du modèle LFM2 sur scénario fictif. [HTTP CPU isolé 47628614731](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47628614731) sur le SHA historique c2a93e5 de #55, N=1 par modèle, adaptateur de test compatible Ollama, non Ollama cible. | Preuves d'inférence expérimentale disponibles ; ne pas assimiler à recette du service canonique actuel #55/#56. Convergence, autorisation et nouvelle preuve sur SHA final requises. |
| Sécurité | Revue Omar du 08/12 sur #53 : contrôle des rôles et sessions, 45/45 checks au SHA dc71940 ; accès anonymes refusés selon RCS-91 ; relectures indépendantes en cours. | Validation des frontières du service d'inférence et revue distante authentifiée encore nécessaires ; aucune donnée patient. |
| Capacité | [Baseline API métier 47546782095](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47546782095), SHA 372ed10, 20 requêtes par palier, concurrence 1/5, 40/40 succès techniques selon RCS-93. | Ce n'est pas une charge LLM. RCS-93 attend le service canonique d'Elias. |
| Fiabilité | Retour arrière et tests applicatifs documentés. | Reprise du backend d'inférence et nouvelle génération après panne contrôlée non démontrées dans les preuves consultées ; RCS-94. |
| Économie | Registres RCS-90 et scénarios hypothétiques ; hébergement Free. | Coût complet/succès métier et couverture ND ; gratuité de l'hébergement ne signifie pas coût total nul. |
| Ratification | RCS-91/92/94/95 en cours ; RCS-93 À faire ; #53/#55/#56 ouvertes. | GO limité à la démonstration académique proposée, sous revue ; NO-GO pour déclarer validé le service d'inférence TP08 canonique et toute production biomédicale. Aucune ratification collective nouvelle. |

Soutenance : le commentaire RCS-68 du 05/12 indique le vendredi 18/12/2026, 15h15–19h30 ; échéance interne du rapport 15/12 conservée. Ne pas réécrire les anciennes échéances à partir de cette seule note. Le présent registre ne revendique aucune nouvelle exécution ou dépense.
