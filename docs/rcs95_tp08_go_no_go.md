# RCS-95 — Consolidation TP08 : coûts, sécurité et décision GO/NO-GO

**Mise à jour : 17/12/2026 — état courant en dernière section ; relevés antérieurs historiques.**  
**Statut : dossier de consolidation — décision collective non ratifiée.**

Ce document rassemble les éléments de preuve disponibles et distingue les résultats CI, les recettes HTTPS, les tests simulés et les essais physiques. Il ne vaut ni autorisation de dépense, ni autorisation de déploiement, ni validation clinique.

## 1. Proposition de décision (à ratifier)

- **Périmètre déjà démontré (constat historique, non ratification d'un GO élargi) :** le MVP RoboCare AI sur Render, dans le périmètre synthétique et contrôlé attesté par la recette HTTPS 9/9 du 10/12/2026.
- **NO-GO TP08 :** aucune inférence canonique RCS-92 n'est encore démontrée ; pas de smoke Ollama réel avant ratification RCS-91 et preuve dédiée.
- **NO-GO production :** production clinique, traitement de données réelles ou exposition publique du service d'inférence restent exclus.
- Aucun fournisseur cloud cible n'est sélectionné.
- Aucun nouveau service cloud, GPU payant ou abonnement ne doit être créé sans décision et budget approuvés.
- La proposition de conserver Render Free / Neon pour la préproduction et d'étudier Azure en priorité, puis AWS et GCP, est une orientation à instruire, pas une ratification.

## 2. État des preuves et limites

| Élément | Preuve disponible | Ce que cela démontre | Ce que cela ne démontre pas |
|---|---|---|---|
| Render LIVE — MVP RoboCare AI | SHA `9446d8a4f0ace10286d1cdd4f1ace89345aba7eb`, déploiement `dep-dcd8n6jm8hqs7386fd10` | Le MVP de démonstration contrôlée a été signalé LIVE sur Render | Le déploiement des PR #75–80 ou une inférence canonique RCS-92 |
| Recette HTTPS | Résultat documenté : 9/9 le 10/12/2026 | Les contrôles HTTPS consignés ont réussi dans leur périmètre | Disponibilité continue, inférence LLM réelle ou validation clinique |
| PR #73 — RCS-91 | SHA courant `9ed5e36ea9c3256938c7c63a3bd55205bdf662f9`, 28/28 checks GitHub Actions terminés avec succès | Les contrôles automatisés associés à ce SHA ont réussi | Ratification de la topologie, validation humaine ou autorisation d'inférence live |
| PR #80 — voix/vision sur appareil RoboCare AI | Preuve historique : SHA `d94b75d60ddc5eee5e8a01759c1da94c8ef515fe`, 33/33 workflows réussis | Les workflows associés à ce commit ont réussi | Déploiement de la PR, fonctionnement sur appareils physiques ou latence LLM de bout en bout |
| CI conversationnelle #80 | Tours conversationnels avec réponse serveur préparée | Le chemin de test conversationnel répond dans ce scénario de test | Une génération LLM réelle et sa latence bout en bout |
| Essais physiques rapportés | Disponibilité intermittente du chatbot texte/voix ; aperçu caméra absent après réactivation | Des anomalies utilisateur doivent être reproduites | Leur cause racine ou leur correction |
| PR #75–80 | Signalées comme brouillons empilés et non déployés dans la coordination du 12/12 | Nécessité de vérifier l'ordre de dépendance avant intégration | Leur état individuel actuel sans nouvelle vérification GitHub |

**Règle de lecture :** une CI verte, un mock, un test HTTP, un résultat de recette HTTPS ou une capture UI ne constitue pas, à lui seul, une preuve d'inférence réelle, de charge, de reprise ou de sûreté clinique.

## 3. Actions de vérification encore nécessaires

### 3.1 RoboCare AI — chatbot texte/voix et caméra

Les problèmes suivants sont rapportés lors d'essais physiques locaux :
- disponibilité intermittente du chatbot texte/voix ;
- aperçu caméra absent après réactivation.

À faire avant de déclarer ces fonctions corrigées :
1. reproduire chaque anomalie sur une machine et un navigateur identifiés ;
2. consigner uniquement les versions, étapes, horodatages et codes d'état nécessaires, sans données personnelles ;
3. vérifier le cycle de vie des flux média, les permissions, l'arrêt/réouverture de la caméra et les transitions d'état UI ;
4. vérifier séparément l'état du moteur vocal, le worker, les erreurs de chargement des modèles et le mécanisme de repli ;
5. ajouter des tests de non-régression automatisés ciblés ;
6. refaire une recette manuelle sur au moins un appareil réel et joindre un rapport minimisé.

Aucune cause racine n'est présumée dans ce document. La PR #80 ne doit pas être déclarée « corrigée » sur la seule base des 33 workflows réussis du SHA historique. Les retours physiques rapportés restent à reproduire sur appareil réel.

### 3.2 Inférence réelle — RCS-92

Le GO du MVP Render ne vaut pas GO de l'inférence TP08. Elias doit fournir, après ratification préalable de RCS-91 :
- un smoke test contre un backend Ollama réel et autorisé, pas un orchestrateur simulé ;
- le SHA exact du code et les versions du runtime/modèle ;
- les contrôles d'endpoint local, de proxy, de modèle attendu et de nombre de tokens ;
- des mesures de latence de bout en bout clairement séparées des tests mockés ;
- une preuve minimisée sans prompt, réponse, secret, identifiant patient ou donnée personnelle.

Ne pas lancer `--allow-live` tant que les portes de RCS-91 ne sont pas validées collectivement.

## 4. Dépendances et responsabilités

| Ticket | Sujet | Responsable indiqué dans la coordination | Condition de passage |
|---|---|---|---|
| RCS-91 | Ratification topologie et frontières | Ayoub | Schéma réel/cible, droits, région, réseau, secrets et budget validés |
| RCS-92 | Smoke d'inférence réelle | Elias | RCS-91 ratifié ; backend et modèle autorisés ; preuve minimisée |
| RCS-93 | Charge | Omar | Mesure sur l'unique service canonique RCS-92 (#56), après validation des garde-fous de #55 désormais convergés dans #56 ; environnement autorisé, seuils et scénarios fixés avant mesure |
| RCS-94 | Reprise après panne | Ayoub | Panne contrôlée, restauration et nouvelle inférence démontrées |
| RCS-66 | Sécurité | Aminata | Revue des contrôles et des risques avant exposition |
| RCS-81/82/89/90 | Comparabilité, coûts, monitoring | Équipe concernée | Mesures comparables, hypothèses et limites explicites |

## 5. Cadre coûts et fournisseurs

Orientation de travail à évaluer :
- Préproduction : conserver Render Free / Neon sous réserve de confirmer limites, quotas, sauvegardes et conditions de conservation.
- Cible future : étudier Azure en priorité, puis AWS et Google Cloud.
- Azure for Students : ne compter aucun crédit avant vérification de l'éligibilité, du solde, de l'échéance et des quotas.

Le chiffrage RCS-90/RCS-82 doit couvrir, pour chacun des scénarios ci-dessous, les postes mesurés ou explicitement ND : calcul CPU/GPU ou API, base de données, stockage objet, trafic sortant, sauvegardes, observabilité, identité/secrets et support. Pour RCS-82, isoler également l'énergie (kWh), le prix unitaire retenu et sa source/date, la durée de calcul, les tâches réussies servant de dénominateur, le coût par tâche réussie et les émissions CO₂e avec facteur/source/version. L'hypothèse historique de 0,25 €/kWh n'est pas un tarif facturé ; la conserver uniquement comme hypothèse de sensibilité tant qu'elle n'est pas validée. Ne pas agréger hypothèses et mesures. Toute donnée absente reste ND.

Trois profils de dimensionnement doivent être chiffrés sans inventer de métriques :
- **S1 — démonstration :** utilisateurs simultanés, requêtes/jour, tokens moyens, heures de calcul, stockage.
- **S2 — préproduction :** mêmes métriques avec hypothèses d'usage récurrent.
- **S3 — charge/cible :** pics de simultanéité, débit, calcul GPU/API et stockage/rétention.

Pour chaque scénario, comparer le coût mensuel total : calcul CPU/GPU ou API, base de données, stockage objet, trafic sortant, sauvegardes, observabilité, identité/secrets et support. Documenter région, SKU, durée, crédits, date du tarif et coût après expiration des crédits. À ce stade, **tous les montants restent ND et aucun plafond budgétaire n'est autorisé**.

Références officielles à revalider au moment du chiffrage :
- Azure for Students : https://azure.microsoft.com/fr-fr/free/students/
- AWS Free Tier : https://aws.amazon.com/free/
- Google Cloud Free : https://cloud.google.com/free

## 6. Portes de décision GO / NO-GO

Le GO historique est limité au MVP déjà démontré sur Render au SHA `9446d8a`. Toute extension du périmètre de démonstration, notamment une nouvelle inférence, exige au minimum :
- topologie et frontières validées par les responsables ;
- données synthétiques uniquement ;
- secrets hors Git et journaux minimisés ;
- modèle, runtime et licence vérifiés ;
- tests de sécurité et procédure d'arrêt disponibles ;
- preuve RCS-92 réelle si une inférence est revendiquée.

Un GO production clinique nécessiterait une validation distincte, beaucoup plus large, qui n'est pas couverte par TP08 et qui n'est pas accordée ici.

**Proposition à ratifier :** conserver le périmètre de démonstration contrôlée déjà attesté pour le MVP historique ; aucun GO élargi n'est accordé ici. **NO-GO** pour la production clinique.

## 7. Historique des preuves

| Date | Référence | Élément | Limites |
|---|---|---|---|
| 10/12/2026 | Coordination projet | Recette HTTPS documentée 9/9 | Périmètre du MVP historique |
| 12/12/2026 | PR #73, SHA initial `d404755a83dc82577ef4f167d03ab080b4af45c4` | 24/24 workflows réussis à ce SHA | Documentation ensuite enrichie ; aucune ratification |
| 12/12/2026 | PR #80, SHA `d94b75d60ddc5eee5e8a01759c1da94c8ef515fe` | 33/33 workflows réussis | Preuve historique ; essais physiques encore à reproduire |
| 12/12/2026 | PR #53 / Render | MVP RoboCare AI : SHA `9446d8a4f0ace10286d1cdd4f1ace89345aba7eb`, déploiement `dep-dcd8n6jm8hqs7386fd10`; recette HTTPS 9/9 documentée à 12:26:56 CET | Référence de démonstration contrôlée uniquement, pas de preuve RCS-92 |
| 12/12/2026 | GitHub #65, #68, #69 | Fusions enregistrées : #65 `73a0914`, #68 `2f4528c`, #69 `6641d36` | Ces fusions ne démontrent aucun nouveau déploiement Render |
| 12/12/2026 | PR #82, commentaire de coordination | Demandes de correction de nom, séparation des décisions GO/NO-GO, liens de preuves et postes de coûts | Le dossier reste préparatoire et non ratifié |
| 12/12/2026 | Coordination projet | Aucun changement de statut Jira, aucune dépense et aucun service cloud créé | Aucun GO supplémentaire |
| 12/12/2026 | PR #53, SHA `72559e1721d0b760708bcdb989036a3383c29a63` | RCS-90 : couverture des coûts/temps, trois tests et matrice de collecte TP08 ; 13/41 workflows réussis, 3 en cours et 25 en attente lors du relevé | Pas de CI complète ni nouveau déploiement ; chiffres réels manquants |
| 12/12/2026 | PR #80, SHA `ec647a683aca975474c5683282456d4e994567b3` | 33 workflows en attente lors du relevé | Ne pas transférer la preuve du SHA historique ; recette physique et licence à vérifier |
| 12/12/2026 | PR #83, SHA `afc6600d9ed3201b15d7220cb2222900b27e5e5c` | 33 workflows en attente lors du relevé | Planning fictif ; aucune migration distante autorisée |

Liens de preuve : [PR #53 — état du MVP et historique des recettes](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/53) ; [workflow de diagnostic audio sur le SHA `9446d8a`](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/48534277137) ; [PR #73 — décision de topologie RCS-91](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/73) ; [PR #80 — voix et vision sur appareil](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/80). Les fusions #65, #68 et #69 sont des événements Git distincts et ne constituent pas une nouvelle recette Render.

Les états CI sont rattachés au SHA indiqué ; ils ne valent pas ratification, recette live ou approbation métier.

## 9. Mise à jour de suivi — 15/12/2026

Cette mise à jour complète l'instantané historique du §8 ; elle ne le réécrit pas rétroactivement.

- **PR #56 / RCS-92 :** commit documentaire `bbcb7c2784b710d71b40d080215ea475936afc06` : la section de minimisation HTTP indique désormais trois tests de régression (libellés de logs, clés JSON dupliquées et corps HTTP tronqués). Les workflows du nouveau commit ont été déclenchés et sont encore en cours au moment du relevé. Aucun smoke Ollama réel n'est revendiqué ; RCS-91 reste un prérequis.
- **PR #73 / RCS-91 :** commit documentaire `746c5f505c1711f899ea2e26ac0a686e90ae55dd` : la référence au HEAD de #56 a été actualisée vers le commit ci-dessus. Aucun résultat de workflow n'était encore retourné pour ce commit au relevé.
- **PR #66 / PostgreSQL V2 :** HEAD `0bcdf6a58372f79388dab3683cc7832e5bee59ca` ; 27 workflows terminés avec succès. Les contrôles de privilèges sont présents et testés ; la décision d'adoption reste collective et distincte de la PR #18 / SQLite V1.
- **PR #82 :** ce dossier reçoit une correction documentaire supplémentaire sur la formulation du GO historique, la condition de mesure RCS-93 et les références de suivi. La CI de ce nouveau commit doit être vérifiée après publication.



Complément RCS-90 : voir `docs/15_rcs90_budget_execution.md` sur le HEAD de la PR #53 précisé ci-dessus. Les valeurs inconnues restent `null` ; les prévisions sont distinctes des observations réelles. Les trois scénarios de sensibilité ne sont ni des tarifs fournisseurs ni des dépenses. Les preuves datées sont des instantanés, à recontrôler au moment de la décision.


## 8. Revue GitHub — état des PR au 14/12/2026, 08:54 UTC

Contrôle direct des HEAD de toutes les PR ouvertes du dépôt. Les nombres ci-dessous sont les check-runs observés sur le SHA indiqué ; ils ne sont ni des approbations humaines, ni une autorisation de fusion.

| PR | HEAD contrôlé | Contrôles réussis | État observé | Lecture |
|---|---|---:|---|---|
| #83 — planification RCS-44 | `0aa7e290` | 40/41 | 1 en cours (Lia) | Attendre le contrôle final Lia ; PR en brouillon |
| #82 — dossier RCS-95 | ce document (relevé du 14/12) | 24/24 workflows | Tous réussis | Dossier documentaire à faire ratifier collectivement |
| #81 — observabilité TP09 | `6e458ba1` | 31/31 | Tous réussis | Contrat JSONL et intégration à faire valider avant sortie du brouillon |
| #80 — Lia voix/vision | `b9df5d95` | 41/41 | Tous réussis | Essais physiques caméra/voix et validation de licence encore requis |
| #79 — OCR local | `ec56c5ec` | 40/40 | Tous réussis | Validation fonctionnelle et licence du runtime à conserver dans le dossier |
| #78 — UX-03 parc | `f9015ced` | 40/40 | Tous réussis | Dépend de la chaîne UX amont |
| #77 — UX-02 sessions | `f26c505f` | 40/40 | Tous réussis | Dépend de la chaîne UX amont |
| #76 — UX-04 interventions | `f2cfeaeb` | 40/40 | Tous réussis | Dépend de la chaîne UX amont |
| #75 — UX-01 dossiers | `ba6dce7f` | 40/40 | Tous réussis | Dépend du socle de gouvernance |
| #74 — RCS-93/94 charge/reprise | `89b617d8` | 31/31 | Tous réussis | Préparation seulement ; pas de preuve de charge/reprise réelle |
| #73 — RCS-91 topologie | `9ed5e36e` | 28/28 | Tous réussis | Décision collective et ratification toujours requises |
| #66 — schéma PostgreSQL multimodal | `0bcdf6a5` | 27/27 workflows | Tous réussis | Correctifs de privilèges livrés et testés ; adoption de la V2 à arbitrer collectivement, sans migration ni usage production |
| #56 — service RCS-92 | `63342be3` | 32/32 | Tous réussis | Service local limité aux fixtures ; pas de preuve d'inférence Ollama réelle |
| #53 — socle RoboCare AI | `72559e17` | 51/51 | Tous réussis | État de fusion bloqué par les règles/revues ; revue indépendante requise |
| #52 — benchmark RCS-77 | `1374e49b` | 33/33 | Tous réussis | Résultats historiques ; ne pas assimiler à un benchmark nouvellement gelé |
| #51 — rapport RCS-64 | `485da911` | 30/30 | Tous réussis | Revue des preuves et des limites des mesures requise |
| #50 — FinOps RCS-82 | `b7ff69d3` | 30/30 | Tous réussis | Revue des hypothèses et des sources tarifaires requise |
| #25 — expérimentation RCS-71 | `93b9d902` | 33/33 | Tous réussis | Reste explicitement exploratoire ; cas non gelés |
| #18 — MCD RCS-41 | `7aaa8ebf` | 34/34 | Tous réussis | Validation métier/diagramme requise ; PR en brouillon |

### Ordre d'intégration à respecter

Les PR UX sont empilées : #53 (socle) → #75 → #76 → #77 → #78 → #79 → #80 → #83. Ne pas fusionner une branche enfant avant que sa base réelle soit intégrée et que les checks soient recalculés sur le nouveau graphe. #83 est construite sur le HEAD de #80 ; ses 40 checks verts ne remplacent pas le check Lia encore en cours.

### Conclusion de la revue

Aucun échec CI n'a été observé sur les HEAD contrôlés. Cela ne rend pas les 19 PR toutes fusionnables : plusieurs restent en brouillon, certaines sont bloquées par les règles de revue, et les validations métier, appareils physiques, migrations distantes et preuves live restent distinctes des tests automatisés. Les garde-fous NO-GO TP08 et NO-GO production ci-dessus restent inchangés.


## 10. Mise à jour vérifiée — 16/12/2026

- **PR #74 / RCS-93/RCS-94** : le runbook de reprise a été complété sur le HEAD `ed5785ed549d85400c998d86eeeeff24166109fc`. Il définit une table de preuve horodatée à renseigner, le calcul du RTO observé et une proposition de seuil `<= 60 s` explicitement soumise à ratification. Les valeurs d'essai restent ND : aucun arrêt/redémarrage Ollama réel n'a été exécuté.
- **CI du HEAD #74 ci-dessus** : 27/27 workflows GitHub Actions terminés avec succès, aucun échec ni job annulé au relevé du 16/12/2026. Cela valide les contrôles automatisés attachés à ce SHA, pas une mesure de charge, un test de panne réel ou une disponibilité SLO.
- **Porte RCS-94** : avant tout essai de panne, ratifier le seuil RTO, l'environnement, l'opérateur, les critères d'arrêt et la stratégie Multi-LLM autorisée. Consigner cause probable/confirmée, risque résiduel et choix repli/attente/refus. Aucun test live ni dépense n'est autorisé par cette mise à jour.

Cette entrée est un instantané de preuve CI et de documentation ; elle ne remplace ni la ratification RCS-91/RCS-95, ni une revue indépendante.


## 11. Premier relevé de clôture — 16/12/2026 (historique, actualisé au §12)

Le dossier compagnon `docs/99_rcs68_dossier_cloture_2026-12-15.md` §7 donne les références courantes : #53 `1a624ee` 43/43, #86 `c73e6e5` 40/40, #74 `ed5785e` 27/27, #81 `abbb73d` 27/27. #18 fusionnée, RCS-41/42 terminés ; #73 fusionnée, décision complétée par Ayoub sur `dev/platform-monitoring` `0cbda74`, §9 non ratifié. #75–80/#83 sont fermées et remplacées par #86 ; les anciennes références de pile du §8 sont historiques. GitHub : 12 PR, 22 branches (9 supprimées par Gémima) ; Jira : 44/95 terminés. Render reste sur `9446d8a`, déploiement du 10/12. Les CI vérifiées ne constituent ni approbation indépendante ni preuve d'inférence, charge, reprise ou recette distante du candidat. La proposition GO/NO-GO du §1 reste non ratifiée. Aucun lancement live, dépense ou migration.


## 12. Consolidation et correction de référence — 16/12/2026

Le dossier compagnon `docs/99_rcs68_dossier_cloture_2026-12-15.md` §8 remplace les références opérationnelles anciennes. #25/#50/#51/#52/#66 ont été fermées sans fusion dans main, leurs HEAD sont ancêtres de `dev/data-benchmark` ; la voie d'intégration est #86 et non plus #52→#50→#51. Le POC V2 reste distinct et non adopté. #53 `e9c0666` 44/44, #86 `aa4bf83` 40/40 ; RCS-65 terminé après revue Omar, RCS-71 en revue après reproduction AI4I. Jira : 45/25/25, GitHub : 7 PR ouvertes et 22 branches. Le numéro 99 évite la collision avec le document UX/UI de #86. Les propositions d'arbitrage React et POC, et le GO/NO-GO RCS-91/95, restent à ratifier. Aucune nouvelle preuve de déploiement, migration, charge ou reprise réelle.


## 17/12/2026 — recette distante finale de l'application Render

Déploiement dep-dci0qkutlv9c73cp6lpg, commit ac98776d1ca1059e1c05b645a7b9dc45395b8d17, résultat enregistré à 2026-12-17T16:30:34.863011154Z UTC. [Rapport JSON](../evidence/rcs68/render_ac98776_remote_roles.json) extrait du journal Render. Les neuf rôles obtiennent PASS, soit 9/9. La recette vérifie les accès, préférences PostgreSQL (réécriture de la même valeur), droits et révocation après déconnexion. Les logs attestent également la configuration email, Google et l'initiation OAuth, sans prouver une inscription réelle. L'accueil sans clé avait déjà été contrôlé. Les modèles CPU ont généré deux réponses de démarrage ; cela ne valide pas leur pertinence métier ni la panne/reprise Ollama. Azure conserve l'ancienne page ; la CI/CD opt-in reste désactivée. Le §9 de RCS-91 compte 3/5 accords (arbitrage délégué par Gémima, Ayoub, Aminata), avis Omar et Elias attendus. La PR #56 est encore Draft, 39/39 workflows sur c69999a. Présentation Render possible avec données fictives ; NO-GO clinique et essai Ollama encore ND.


## État courant — 17/12/2026, clôture

- Architecture de démonstration : Azure existant en priorité, Render/Neon en secours ; accord Gémima confirmé, RCS-91 à 5/5 avis favorables sous conditions. Aucun GO collectif élargi ni production clinique.
- Azure : authentification API 9/9 rapportée dans RCS-95 (11033), connexion navigateur administrateur confirmée par la coordination ; persistance PostgreSQL après redémarrage et reprise applicative 18,522 s rapportées. Ne pas assimiler à une recette graphique 9/9 ou à une reprise Ollama.
- Lia : génération CPU FR/EN rapportée, pertinence métier non validée. RCS-92/93/94 live restent soumis aux portes de sécurité et de ratification ; aucune mesure nouvelle revendiquée.
- Crédit Azure communiqué 90/91 EUR, à confirmer sur portail ; coûts managés ND, aucune dépense nouvelle autorisée. CI/CD Azure conditionnée à OIDC/RBAC et contrôle budgétaire.
- GitHub : #88 fusionnée dans dev/governance-integration ; #89 CI 38/38, revue indépendante attendue ; #56 Draft ; #90 et #91 candidats documentaires Draft. Les anciennes listes de PR ci-dessus sont historiques.


## Industrialisation et délivrance utilisateur — préproduction vers production technique

Render Free a servi de MVP/préproduction pour valider les parcours, les sessions et la persistance. Azure Container Apps constitue l'environnement cloud principal de production technique dans le périmètre académique contrôlé, avec Render/Neon en secours. L'utilisateur accède à l'application SaaS par HTTPS depuis son navigateur sans installer Python, Docker, Ollama ou les poids des modèles sur son poste. Le parcours A local reste un environnement expérimental distinct, non le mode de distribution principal. La portabilité utilisateur repose sur le navigateur ; la portabilité du déploiement repose sur l'image conteneur et la configuration externe, avec adaptations propres au fournisseur. Les secrets et données restent côté serveur. Azure permet de configurer ressources CPU/RAM, révisions, autoscaling, identité, observabilité et éventuellement des services modèles séparés sous réserve de budget et de validation. Ces possibilités ne prouvent ni un gain de performance mesuré ni un GPU effectivement déployé. Comparer à charge, modèle et qualité identiques : latence p50/p95, démarrage à froid, débit, erreurs, coût par tâche réussie et couverture énergétique. Les mesures comparatives manquantes restent ND. La production technique académique ne vaut pas qualification clinique, SLA contractuel ou ratification RCS-91 ; aucune nouvelle dépense ou exposition publique du moteur d'inférence n'est autorisée.


## Distribution utilisateur : adresse et inventaire modèles

Adresse Azure actuelle : https://robocare-sentinel.redcoast-3909ee01.francecentral.azurecontainerapps.io. Cible UX : domaine personnalisé HTTPS, DNS sous contrôle de l'équipe, certificat valide, vérification des cookies, OAuth et redirections ; aucun achat ni changement DNS sans accord. Conserver l'adresse native comme secours technique. Inventaire IA : distinguer génération LFM2-350M CPU rapportée sur Azure et service canonique Multi-LLM #56 encore Draft ; Elias doit confirmer modèle/version, emplacement d'exécution, image, licence et preuve par modèle. Ne pas présenter tous les modèles comme hébergés sur Azure sans inventaire vérifié. #89 fusionnée dans main efc2e9a46cf2571c5ffe2142e645c795ac19cc2e ; déploiement distant distinct.


## Archive de coordination issue de main — relevé antérieur du 17/12

Ce relevé est historique ; les décisions et preuves plus récentes du présent document prévalent.

### Relevé historique de coordination

Ce relevé décrit un état antérieur. La refonte Omar #86 est fusionnée dans `dev/governance-integration` (b2ef92a), #85 fermée sans fusion sur décision de coordination, React différé. Le candidat applicatif `a06b96f18c8dd14d33ecc0a2430e0c2bd089e83d` est en préproduction Render (déploiement `dep-dchj3tqvcj2c73c5rg1g`, healthz alive). Le commit documentaire `8c24b47282eba407702076e2a888687960bb7a7e` avait 61/61 check-runs réussis. Les migrations v8.1/v9/v10 ont été exécutées sur Neon avec instantané et restauration isolée contrôlés (16 tables, 79 colonnes, 24 lignes historiques), voir [procédure et preuve](100_rcs_migrations_v9_v10_procedure.md). Ce n'est pas une adoption du POC V2 ni une preuve de recette humaine distante de neuf profils. Lia : CI synthétique, actifs locaux et moteur réel à vérifier sur Render.

#82 est fusionnée dans dev/platform-monitoring (`3666773701df5e5d0dcf788f1f65fa2bdd4fe26b`) après revue documentaire de coordination; aucune ratification implicite. RCS-23/26/27 terminés par coordination sur leur périmètre documentaire/faisabilité, 49/95 Jira terminés à ce relevé. OneDrive consolidé le 17/12 et mis à jour en ligne par Gémima (confirmation de la coordinatrice). Aminata doit compléter les documents existants, sans inventer de preuves ni dupliquer le dossier.

**Décision de pilotage :** Azure cible à réaliser pour les modèles et capacités, Render+Neon repli stable. Azure for Students annoncé par Ayoub ; aucun solde, quota, coût ni instance miroir réellement vérifiés ici. La cible ne vaut pas accord pour dépense, exposition publique d'Ollama, inférence live ni production clinique. Conserver les portes RCS-91 à 95 ; autorisation et preuves distinctes. #53 reste soumise à la protection de main et à l'approbation indépendante du HEAD intégré. Le dossier de clôture est préparatoire, pas un GO de production.


## Relevé du 18/12 — portes de campagne distinctes

Le Parcours A local est préparé, pas exécuté : avis §9 RCS-91 5/5 sous conditions, modèles Ollama Qwen/SmolLM2 pré-téléchargés par Ayoub et digests rapportés (§6, Jira 11133–11134), CI #56 39/39 au SHA `be25636082bdc1628c18f2fae1814bab93e6fb65`. Le statut Draft est maintenu au relevé. Elias doit confirmer l'arbitrage HTTP standard-library/FastAPI et les seuils §5.2, notamment RTO <= 60 s ; Omar doit confirmer par écrit le protocole et la machine pour RCS-93. Une sortie de Draft autorise une revue, pas une fusion ni une campagne live. Les autres portes §7 demeurent applicables. Aucune valeur SLO n'est ratifiée par ce relevé.

| Étape | Preuve requise | État |
|---|---|---|
| RCS-92 | smoke Ollama réel avec commit, runtime, droits, digests et configuration contrôlés | ND |
| RCS-94 | readiness 503 pendant arrêt Ollama, reprise 200 et génération valide, délai selon seuil pré-ratifié | ND |
| RCS-93 | deux paliers sur la même machine, 12/1 puis 18/3, arrêt si palier 1 non conforme, agrégats minimisés | ND |
| Azure | disponibilité web, révision/digest et recette authentifiée séparés de l'inférence | application documentée ; inférence active ND |

Le test de reprise Azure/BDD de 18,522 s ainsi que les générations LFM2 historiques FR/EN ne remplacent pas RCS-94 Ollama. Le corpus opérationnel T01 du service #56 est distinct de la proposition de gel RCS-74 ; aucun résultat H2 n'est déduit. Domaine personnalisé reporté après soutenance pour préserver le gateway ; aucun achat ni modification de DNS. Décision de repli C si une condition manque. RCS-95 reste en cours.
