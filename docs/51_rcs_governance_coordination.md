# RCS-11 / RCS-13 / RCS-15 / RCS-17 — dossier de coordination (05/12/2026)

Proposition soumise à l'équipe, pas d'accord présumé. Référence : fiche équipe V1 contenant actualisation du 24/11, bibliothèque V3.8, CDC V1.5 de l'archive OneDrive du 05/12. PR #49 fusionnée ; branches de rôle protégées.

## RCS-11 — Charte à ratifier
- Canal quotidien : Jira pour état, preuves et blocages ; WhatsApp pour coordination ; OneDrive pour documents privés ; GitHub pour code et preuves autorisées.
- Un responsable par branche permanente, PR cohérente vers main, revue indépendante, CI, résolutions des discussions. Merge commit pour branche permanente, squash pour temporaires ; aucune suppression dev/* ni force push. Tickets Jira dans commits/PR. Ne pas déplacer les travaux des PR historiques non intégrées.
- Toute décision importante : objet, options, risque, responsable, date et preuve dans le registre. Désaccord : discussion avec binôme, puis arbitrage collectif. Pas de vote ou approbation inventés.
- Cadence proposée jusqu'au 18/12 : point asynchrone quotidien (avancement, obstacle, prochaine action), revue courte après changement significatif, rétrospective à la revue finale. Créneaux à confirmer ; pas de disponibilité individuelle publiée.
- DoR : critère, source/licence, périmètre et dépendances, pilote/relecteur. DoD : livrable, tests, preuve, limites, revue, Jira synchronisé. Cas sensibles refusés, pas de commande machine, aucune dépense sans accord.
- Ratification : Gémima, Aminata, Omar, Elias, Ayoub : chacun confirme ou propose amendement dans le canal privé. État de ratification : ND.

## RCS-13 — Matrice 0–3 préparée sur les déclarations du document équipe
ND = niveau non déclaré ; les scores ci-dessous sont uniquement les déclarations explicites sur les sous-compétences, non des agrégats ni des notes attribuées par IA. Les profils Gémima et Aminata décrivent des compétences qualitatives mais sans niveau chiffré. Le groupe doit compléter la matrice et la valider.
| Compétence | Gémima | Aminata | Omar | Elias | Ayoub |
|---|---|---|---|---|---|
| Analyse fonctionnelle/BPMN | ND | ND | ND | ND | 1 (analyse/chiffrage) |
| Jira/Agile | ND | ND | 2 (Agile) | ND | 2 (Agile) |
| Python | ND | ND | 2 | 3 | 1 |
| API/full stack | ND | ND | ND | 2 | 3 |
| SQL/BDD | ND | ND | 2 | 2 | 3 |
| JMerise | ND | ND | ND | ND | ND |
| ML/diffusion | ND | ND | 1 (data science/IA) | 2 (PyTorch ; TF 1) | 1 (IA) |
| LLM/Green AI | ND | ND | 1 (GenAI) | ND | 1 (GenAI) |
| Git/GitHub | ND | ND | 2 | 2 | 3 |
| Tests/QA | ND | ND | ND | ND | 3 |
| Communication écrite | ND | ND | ND | 1–2 | ND |
Niveaux 0 découverte, 1 bases, 2 autonome sur tâches courantes, 3 avancé. Ne jamais transformer ND en zéro. Chaque membre valide/ajuste son autoévaluation et cible ; preuve de progression reliée à un ticket.

## RCS-15 — Contrôle des accès
Jira RCS répond et contient 95 tickets ; attributions des cinq membres visibles. Cela prouve l'accès de la coordination, pas les permissions effectives des autres. Test à réaliser par chaque membre : ouvrir RCS, consulter son ticket, créer un ticket test uniquement si convenu puis l'archiver/identifier sans perturber le backlog ; attester compte, date, résultat et erreur si applicable. Pas de mot de passe ni capture de données personnelles. Omar relit. Aucun accès individuel présumé.

## RCS-17 — reprise du calendrier
Référentiel OneDrive du 24/11 : S0 24–29/11, S1 30/11–06/12, S2 07–13/12, S3 14–15/12, soutenance 18/12 (15h15–19h30). Les anciens créneaux proposés dans docs/15_rcs17_sprint0_demarrage.md sont historiques. Ne pas démarrer/fermer de sprint sur cette seule proposition. Capacité réelle à confirmer séparément via planning/rcs17_capacity.csv (agrégats autorisés uniquement).
Priorités proposées : avant le 06/12, revue PR #18/#32, prérequis données et gel J1/J2 ; 07–13/12, TP08 local si autorisé, tests, intégration et preuves ; 14–15/12, consolidation et répétition ; 16–17/12, marge proposée. Toute date est une cible, non une validation. Préparer les interfaces en parallèle. Si preuve absente, montrer la limitation et le plan C honnête. Ayoub valide périmètre/calendrier, cinq membres valident engagements.

## Contrôle de coordination
Gémima pilote et fournit preuves ; les relecteurs Jira restent inchangés. Aucun résultat de vote, permission, disponibilité ou capacité n'est inventé.

## Contrôle Jira réel du 05/12 — Scrum board 1
Le Sprint S0 (24–29/11) est toujours **actif** et hors date ; S1 (30/11–06/12), S2 (07–13/12) et S3 (14–15/12) sont **futurs**. Les dates historiques sont configurées mais l'état de lancement réel n'est pas aligné. Ne pas clôturer S0 ou déplacer automatiquement les tickets : vérifier le contenu restant et faire approuver le report lors d'un point collectif. Soutenance 18/12 (15h15–19h30). Jira est la source de vérité pour statuts et engagements. Les cinq capacités restent à confirmer.

## Dossier d'accès et disponibilité — actualisation du 05/12

Contrôle de la liste des utilisateurs assignables du projet RCS : les cinq membres figurent comme actifs et assignables. Contrôle du filtre de projets accessibles en création : RCS est retourné pour le compte de coordination. Cela constitue une preuve de droit de création pour ce compte, pas pour les quatre autres. Les autres doivent confirmer consultation et disponibilité de la fonction de création sur RCS, avec une preuve appropriée ; ne pas créer quatre tickets artificiels. Si le test de création est nécessaire, utiliser un ticket de travail réellement prévu avec l'accord du groupe ou une preuve existante attribuable au compte.

Calendrier constaté : S0 actif (24–29/11), S1 futur (30/11–06/12), S2 futur (07–13/12), S3 futur (14–15/12). Objectif S3 actualisé dans Jira : marge 16–17/12 et soutenance 18/12 à 15h15–19h30. Proposition de régularisation : inventorier les tickets S0 non terminés, reporter explicitement ceux qui restent nécessaires vers le sprint approprié et acter les capacités ; ne pas falsifier la date de démarrage. Ayoub doit valider calendrier et périmètre avant changement des états. Réunion synchrone facultative, suivi asynchrone quotidien, revue à chaque livraison.

RCS-13 : profils et scores déclarés sont déjà compilés. Pour la validation des niveaux encore ND, chaque membre confirme ses compétences maîtrisées et ses objectifs d'apprentissage ; ne pas déduire une note numérique d'une contribution GitHub. Les preuves techniques de la coordination incluent RCS-54 (API/permissions, tests et interface), RCS-38 (monitoring et qualité), RCS-26/27 (cartographie des données), RCS-69/81 (protocoles), RCS-95 (préparation TP08). Ces éléments justifient un profil qualitatif, pas une autoévaluation signée.


## RCS-13 — preuves qualitatives de contribution et validation restante

La contribution de coordination est documentée avec des liens vérifiables, sans transformer les contributions en notes d'autoévaluation :

| Domaine | Preuve de réalisation | Niveau personnel |
|---|---|---|
| Jira / gouvernance | Affectations RCS, registre des décisions et dossier de coordination | ND — à déclarer |
| Python / API / tests | [PR #53](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/53), recette [47569271760](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47569271760) | ND — à déclarer |
| Frontend / UX | PR #57 à #60 ; [prototype publié](https://gemimaondele.github.io/Generative-ai-and-diffusion-models-project/platform/) | ND — à déclarer |
| Données / provenance | AI4I, Loghub agrégé, MIMII vérifié ; [preuve MVP](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47569271760) | ND — à déclarer |
| FinOps / décision | Calculateur RCS-90 et scénarios hypothétiques, dossier RCS-95 | ND — à déclarer |
| IA générative | Protocoles et intégration de préparation ; aucune inférence réelle revendiquée | ND — à déclarer |

À valider par chacun des cinq membres : niveau 0–3 par compétence, objectif de progression, preuve et confirmation de la matrice. Aminata contrôle les critères. Ce complément termine la collecte des preuves disponibles de coordination, pas l'autoévaluation des personnes.


## Décision de coordination — 17/12/2026

Gémima confirme le périmètre : **Omar est responsable de la refonte UX/UI et Lia ; #86 est la référence fonctionnelle du rendu.** Elias conserve IA générative/diffusion/Multi-LLM ; les idées React pourront être réutilisées après arbitrage, mais #85 est différée et fermée sans fusion (HEAD `5b425cb663f719f88b39e1347b86beb983e7ea33`, archive épinglée, branche conservée jusqu'au contrôle de provenance). #86 fusionnée avec historique dans `dev/governance-integration` au commit `b2ef92a390ca2dca27f431f9639df2e3b85565ec`. Exception de coordination limitée à cette intégration de développement, sans assimilation à une recette humaine, approbation indépendante ou GO hébergé. Protection de main maintenue ; revue et CI du nouveau #53 requises.

**Règle de travail décidée** : exclusivement les cinq branches de rôle existantes, aucune nouvelle branche temporaire GitHub :

| Branche permanente | Responsable |
|---|---|
| dev/governance-integration | Gémima |
| dev/data-benchmark | Omar |
| dev/functional-ux-quality | Aminata |
| dev/genai-diffusion-llm | Elias |
| dev/platform-monitoring | Ayoub |
| main / gh-pages | Intégration et publication contrôlées par la coordination |

Chaque responsable pousse uniquement sur sa branche ; contribution transversale via revue et coordination, sans force-push ni réécriture. Épurer les anciennes branches temporaires après preuve de conservation des commits ou archivage de provenance. L'interdiction opérationnelle est décidée ; **elle n'est pas encore techniquement imposée** : lecture GitHub du 17/12, ruleset 27460937 sur main imposant 1 approbation/CI, et 28145351 empêchant suppression et push non fast-forward sur dev/*, mais aucune restriction de création ni ACL individuelle dans ces deux règles. Le connecteur ne propose pas l'administration des rulesets ni la suppression des références ; action administrateur GitHub à effectuer, sans désactiver les protections existantes. Une branche isolée Neon de recette n'est pas une branche de développement GitHub.

### Suite de l'arbitrage — 17/12/2026

La coordination a autorisé une exception opérationnelle pour la préproduction uniquement. Candidat #53 `a06b96f` : 61/61 contrôles réussis, snapshot Neon restauré et contrôlé, v8.1/v9/v10 appliquées de façon additive, déploiement Render `dep-dchj3tqvcj2c73c5rg1g` live, healthz `alive`. Preuves et limites : [docs/100](100_rcs_migrations_v9_v10_procedure.md#8-exécution-de-préproduction--17122026-exception-de-coordination). La fusion dans main reste subordonnée à l'approbation indépendante ; aucune validation humaine des neuf profils inventée. Branches temporaires et règles administratives toujours à traiter avec une session GitHub autorisée.


## RCS-11 — déclaration individuelle d’approbation (18/12/2026)

Le 18/12/2026, Gémima a explicitement déclaré dans la conversation de coordination : « Je confirme et j'approuve la charte RCS-11 ». Cette déclaration est également consignée dans Jira RCS-11, commentaire 11257. Elle constitue une approbation textuelle individuelle de Gémima uniquement ; elle n'est pas une signature électronique ou cryptographique. Les confirmations d'Aminata, Omar, Elias et Ayoub restent **ND / à recueillir**. Le critère Jira exigeant l'approbation des cinq membres n'est donc pas encore satisfait et le ticket reste en revue.
