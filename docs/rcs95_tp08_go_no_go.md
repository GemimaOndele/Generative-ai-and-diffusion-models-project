# RCS-95 — Consolidation TP08 : coûts, sécurité et décision GO/NO-GO

**Mise à jour : 14/12/2026**  
**Statut : dossier de consolidation — décision collective non ratifiée.**

Ce document rassemble les éléments de preuve disponibles et distingue les résultats CI, les recettes HTTPS, les tests simulés et les essais physiques. Il ne vaut ni autorisation de dépense, ni autorisation de déploiement, ni validation clinique.

## 1. Décision à date

- **GO MVP :** le MVP RoboCare AI déjà démontré sur Render, dans le périmètre synthétique et contrôlé attesté par la recette HTTPS 9/9 du 10/12/2026.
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
| RCS-93 | Charge | Omar | Environnement autorisé, seuils et scénarios fixés avant mesure |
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

**Décision à date : GO démonstration contrôlée uniquement ; NO-GO production clinique.**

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

Complément RCS-90 : voir `docs/15_rcs90_budget_execution.md` sur le HEAD de la PR #53 précisé ci-dessus. Les valeurs inconnues restent `null` ; les prévisions sont distinctes des observations réelles. Les trois scénarios de sensibilité ne sont ni des tarifs fournisseurs ni des dépenses. Les preuves datées sont des instantanés, à recontrôler au moment de la décision.
