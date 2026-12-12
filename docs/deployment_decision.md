# RCS-91 — Décision de topologie TP08

**Version de travail — 09/12/2026. Statut : NON RATIFIÉE.**  
Pilote Jira : Ayoub Manie. Contributions attendues : Omar (données/stockage), Gémima (arbitrage architecture/coûts), Aminata (sécurité et revue métier), Elias (service d'inférence).

Ce document prépare la décision demandée par le sujet TP08. Il ne constate pas une infrastructure réellement déployée et ne vaut ni autorisation de dépense, ni autorisation de traitement de données, ni GO production.

## 1. Décision à ce stade

**NO-GO pour l'inférence live et tout déploiement exposé tant que la topologie, les droits et les frontières de sécurité ne sont pas collectivement validés.**

Le parcours A est la préférence pédagogique à instruire, pas un choix ratifié. Le parcours C demeure le repli honnête si aucun environnement autorisé et vérifiable n'est disponible. Le parcours B est optionnel et exige un budget et des autorisations distincts.

## 2. Comparaison des parcours

| Parcours | Architecture envisagée | Avantages | Conditions et risques | État |
|---|---|---|---|---|
| A — local CPU | Docker Compose privé, Ollama local, FastAPI liée à 127.0.0.1 | Périmètre maîtrisable, pas de GPU distant, adapté à une démonstration pédagogique | Matériel/RAM à confirmer ; droits et licence de chaque modèle ; réseau Docker privé ; aucun port d'inférence public ; secrets hors Git ; preuve de génération réelle sur le SHA final | Préférence à instruire, non validée |
| B — GPU distant | VM NVIDIA Linux autorisée, moteur compatible vLLM, accès par tunnel SSH | Capacité potentiellement supérieure | Dépenses, identité et accès, région/rétention, sécurité réseau, arrêt des ressources, justificatifs et coût complet à approuver avant création | Option non autorisée |
| C — sans inférence | Tests logiciels, vérifications de contrat et démonstration explicitement simulée | Permet de poursuivre la préparation sans prétendre à une génération réelle | Ne satisfait pas la preuve d'inférence TP08 ; afficher explicitement NO-GO technique | Repli si A/B indisponibles |

## 3. Frontières de sécurité minimales

- API locale liée à `127.0.0.1`, jamais exposée directement à Internet.
- Réseau interne Docker ; seuls les composants nécessaires communiquent entre eux.
- Aucun port Ollama/vLLM publié ; pour B, accès par tunnel SSH et autorisation explicite.
- Secrets et jetons dans un fichier local non versionné ; aucun secret dans les logs, captures ou artefacts.
- Aucun prompt, réponse, donnée patient ou identifiant direct dans Git ou `evidence/smoke.json`.
- Données synthétiques/fictives uniquement pour la recette ; aucun accès hospitalier ou fabricant sans droit documenté.
- Redirections, proxy implicite et endpoints non locaux interdits au transport Ollama du service RCS-92.
- Modèles A/B : nom, version, empreinte, licence, droits d'usage et éventuelle autorisation de transfert consignés avant exécution.
- Arrêt immédiat en cas de fuite, d'exposition réseau, de modèle non autorisé ou de configuration non conforme.

## 4. Éléments à renseigner par l'équipe

| Élément | Valeur constatée | Responsable / validation |
|---|---|---|
| Parcours retenu A/B/C | À décider collectivement | Ayoub + Gémima + Omar + Aminata |
| Machine / OS / CPU / RAM | ND — à relever sur l'hôte autorisé | Ayoub |
| Runtime et version | ND — à relever | Ayoub / Elias |
| Modèle(s), version(s), empreintes | ND — à relever et vérifier | Elias |
| Licence et droits d'utilisation | ND — preuve documentaire requise | Gémima / Aminata |
| Région, rétention, transferts | Sans objet pour A si confirmé local ; ND pour B | Aminata / Gémima |
| Réseau, ports, comptes, secrets | Schéma réel à joindre | Ayoub |
| Coût et plafond autorisé | Aucun budget autorisé par ce document | Gémima / Omar |
| Plan de repli et arrêt | À confirmer selon parcours retenu | Ayoub |

## 5. Portes de validation avant RCS-92 live

1. Le schéma réel et la cible sont documentés, comparés et approuvés.
2. Les droits, licences, régions, transferts et rétentions sont vérifiés pour chaque modèle et jeu de données.
3. Les secrets, interfaces réseau et journaux sont contrôlés ; les tests négatifs pertinents passent.
4. Le matériel et les limites de ressources sont connus.
5. Le budget éventuel est explicitement autorisé ; aucun cloud payant ne doit être créé avant cette autorisation.
6. L'équipe autorise explicitement une recette locale, synthétique et non clinique.
7. Le commit et la configuration de la recette sont épinglés pour permettre la preuve RCS-92.

En cas d'absence d'une de ces validations, rester sur le parcours C et ne pas exécuter `--allow-live`.

## 6. Liens avec les autres tickets TP08

- RCS-92 : service local et preuve d'une inférence réelle, uniquement après les portes ci-dessus.
- RCS-93 : charge, avec deux paliers sur un environnement autorisé et des seuils définis avant mesure.
- RCS-94 : panne contrôlée, reprise, readiness et nouvelle inférence.
- RCS-95 : consolidation des preuves, coûts, sécurité et décision GO/NO-GO.
- RCS-66 / RCS-89 : exigences de sécurité, minimisation des traces et monitoring.

Une CI verte, un mock, un test HTTP ou une recette de l'application métier ne démontrent pas à eux seuls une inférence réelle, une capacité de charge ou une reprise du backend.

## 7. Décision collective — à compléter

| Rôle | Décision / réserves | Nom | Date | Référence de validation |
|---|---|---|---|---|
| Exploitation / topologie | En attente | Ayoub | — | — |
| Architecture / coûts | En attente | Gémima | — | — |
| Sécurité / métier | En attente | Aminata | — | — |
| Données / stockage | En attente | Omar | — | — |
| Service / preuve d'inférence | En attente | Elias | — | — |

**Statut final de ce document : BROUILLON — NON RATIFIÉ.** La mise à jour des champs ci-dessus et l'accord explicite de l'équipe sont requis avant de faire évoluer le statut de RCS-91 ou d'autoriser l'inférence live.


## Précisions données / stockage et preuves RCS-93

- Pour la recette TP08, le stockage de référence reste le schéma SQLite versionné dans `sql/001_init_schema.sql`. Le schéma PostgreSQL v2 présenté dans la PR #66 demeure une proposition non adoptée ; il ne constitue pas la cible retenue par cette décision.
- Les sorties de charge RCS-93 (`outputs/rcs93_load_*`, CSV par requête et résumé JSON) sont des artefacts de mesure minimisés : identifiant de fixture synthétique, stratégie, statuts HTTP, latences et métadonnées machine. Elles ne doivent contenir ni prompt, ni réponse, ni trace_id individuel.
- Ces sorties ne sont pas versionnées dans Git tant que la campagne, les seuils et les conditions d'exécution n'ont pas été ratifiés. Les résultats restent ND tant qu'aucune campagne autorisée n'a été exécutée.
