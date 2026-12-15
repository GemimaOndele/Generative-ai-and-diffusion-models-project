# RCS-91 — Décision de topologie TP08

**Version de travail — 12/12/2026. Statut : NON RATIFIÉE.**  
Pilote Jira : Ayoub Manie. Contributions attendues : Omar (données/stockage), Gémima (arbitrage architecture/coûts), Aminata (sécurité et revue métier), Elias (service d'inférence).

Ce document prépare la décision demandée par le sujet TP08. Il ne constate pas une infrastructure réellement déployée et ne vaut ni autorisation de dépense, ni autorisation de traitement de données, ni GO production.

## 1. Décision à ce stade

**NO-GO pour l'inférence live et tout déploiement exposé tant que la topologie, les droits et les frontières de sécurité ne sont pas collectivement validés.**

Le cadrage de coordination du 12/12 propose de conserver **Render Free / Neon pour la préproduction**, d'étudier **Azure en priorité** pour une cible future, puis de comparer AWS et GCP. Cette orientation est une proposition de travail, pas une décision d'architecture ratifiée. Azure for Students n'est envisageable que si des crédits sont effectivement disponibles et si les quotas, conditions et régions conviennent.

Le parcours A est la préférence pédagogique à instruire, pas un choix ratifié. Le parcours C demeure le repli honnête si aucun environnement autorisé et vérifiable n'est disponible. Le parcours B est optionnel et exige un budget et des autorisations distincts.

## 2. Comparaison des parcours TP08

| Parcours | Architecture envisagée | Avantages | Conditions et risques | État |
|---|---|---|---|---|
| A — local CPU | Docker Compose privé, Ollama local, FastAPI liée à 127.0.0.1 | Périmètre maîtrisable, pas de GPU distant, adapté à une démonstration pédagogique | Matériel/RAM à confirmer ; droits et licence de chaque modèle ; réseau Docker privé ; aucun port d'inférence public ; secrets hors Git ; preuve de génération réelle sur le SHA final | Préférence à instruire, non validée |
| B — GPU distant | VM NVIDIA Linux autorisée, moteur compatible vLLM, accès par tunnel SSH | Capacité potentiellement supérieure | Dépenses, identité et accès, région/rétention, sécurité réseau, arrêt des ressources, justificatifs et coût complet à approuver avant création | Option non autorisée |
| C — sans inférence | Tests logiciels, vérifications de contrat et démonstration explicitement simulée | Permet de poursuivre la préparation sans prétendre à une génération réelle | Ne satisfait pas la preuve d'inférence TP08 ; afficher explicitement NO-GO technique | Repli si A/B indisponibles |

## 3. Comparaison des hébergements — étude sans engagement

Le cadrage du 12/12 demande de comparer Azure (priorité d'étude), AWS et Google Cloud pour une éventuelle cible future. **Aucun fournisseur n'est sélectionné.** Les pages officielles suivantes servent uniquement de points d'entrée ; elles ne constituent ni un devis ni une preuve d'éligibilité à un programme gratuit.

| Option | Usage à étudier | Vérifications obligatoires avant décision | Statut |
|---|---|---|---|
| Render Free / Neon | Préproduction actuelle | Limites du plan gratuit, veille/suspension, stockage, sauvegardes, quotas, localisation et conditions de conservation | À conserver pour la préproduction, sous réserve de revalidation des limites |
| Microsoft Azure | Première option à chiffrer pour la cible ; vérifier Azure for Students | Crédits réellement disponibles, expiration, quotas GPU, régions, coûts réseau/stockage, identité, logs, sauvegardes, conditions d'usage | Priorité d'étude, non approuvée |
| AWS | Comparateur cloud | Éligibilité Free Tier, durée et plafonds, quotas GPU, régions, coûts réseau/stockage, IAM, sauvegardes et arrêt des ressources | À comparer |
| Google Cloud | Comparateur cloud | Crédits et échéance, quotas GPU, régions, coûts réseau/stockage, IAM, sauvegardes et arrêt des ressources | À comparer |

Références officielles consultées comme points de départ (conditions et tarifs à revérifier au moment du chiffrage) :
- Azure for Students : https://azure.microsoft.com/fr-fr/free/students/
- AWS Free Tier : https://aws.amazon.com/free/
- Google Cloud Free : https://cloud.google.com/free

### 3.1 Scénarios de dimensionnement et de coût

Les trois scénarios ci-dessous sont des **profils de calcul à renseigner**, pas des volumes observés ni des estimations tarifaires. Aucun montant ne doit être publié comme coût réel avant sélection de région, SKU, durée, stockage et trafic.

| Paramètre | S1 — Démonstration | S2 — Préproduction | S3 — Charge / cible |
|---|---:|---:|---:|
| Utilisateurs simultanés | À mesurer / confirmer | À définir | À définir |
| Requêtes IA par jour | À mesurer / confirmer | À définir | À définir |
| Tokens moyens entrée / sortie | À mesurer / confirmer | À définir | À définir |
| Heures de calcul par mois | À mesurer / confirmer | À définir | À définir |
| Stockage objet / logs | À mesurer / confirmer | À définir | À définir |
| Région et résidence des données | À confirmer | À confirmer | À confirmer |
| GPU ou API externe | Non présumé | À comparer | À comparer |
| Coût mensuel estimé (compute + réseau + stockage + observabilité) | ND | ND | ND |
| Plafond budgétaire autorisé | Aucun | Aucun | Aucun |

Pour chaque fournisseur, le chiffrage doit inclure le coût total mensuel et les coûts variables : calcul CPU/GPU ou API, stockage, trafic sortant, base de données, sauvegardes, observabilité, secrets/identité et éventuels frais de support. Indiquer les hypothèses, les dates de consultation, les crédits réellement éligibles et le coût après expiration des crédits. **Ne pas assimiler un crédit promotionnel à un service durablement gratuit.**

## 4. Architecture cible à instruire

La comparaison doit couvrir au minimum les composants suivants, sans présumer de leur création :
- API métier conteneurisée ;
- PostgreSQL, en distinguant clairement la base de préproduction actuelle de la cible future ;
- stockage objet pour les seuls artefacts autorisés ;
- service IA séparé (CPU/GPU local ou distant, ou API externe sous budget et autorisation) ;
- identité et gestion des rôles ;
- secrets hors dépôt et rotation ;
- réseau privé, segmentation et contrôle des sorties ;
- observabilité, métriques et journaux minimisés ;
- sauvegardes, restauration testée et procédure de rollback.

Le schéma réel et la cible sont distincts : SQLite V1 est la référence de recette locale ; PostgreSQL (Neon) est le moteur de préproduction documenté, et PostgreSQL/JSONB la cible logique proposée. Le schéma PostgreSQL V2 (#66) est une proposition additive distincte, techniquement approuvée sur le HEAD `0bcdf6a` par Elias, mais dont l'adoption et la migration ne sont pas ratifiées.

## 5. Frontières de sécurité minimales

- API locale liée à `127.0.0.1`, jamais exposée directement à Internet.
- Réseau interne Docker ; seuls les composants nécessaires communiquent entre eux.
- Aucun port Ollama/vLLM publié ; pour B, accès par tunnel SSH et autorisation explicite.
- Secrets et jetons dans un fichier local non versionné ; aucun secret dans les logs, captures ou artefacts.
- Aucun prompt, réponse, donnée patient ou identifiant direct dans Git ou `evidence/smoke.json`.
- Données synthétiques/fictives uniquement pour la recette ; aucun accès hospitalier ou fabricant sans droit documenté.
- Redirections, proxy implicite et endpoints non locaux interdits au transport Ollama du service RCS-92.
- Modèles A/B : nom, version, empreinte, licence, droits d'usage et éventuelle autorisation de transfert consignés avant exécution.
- Pour chaque cloud : région, sous-réseaux, règles entrantes/sortantes, identité, secrets, journalisation, rétention, sauvegardes et procédure de suppression documentés.
- Arrêt immédiat en cas de fuite, d'exposition réseau, de modèle non autorisé ou de configuration non conforme.

## 6. Éléments à renseigner par l'équipe

| Élément | Valeur constatée | Responsable / validation |
|---|---|---|
| Parcours retenu A/B/C | À décider collectivement | Ayoub + Gémima + Omar + Aminata |
| Préproduction | Render Free / Neon, proposition de maintien | Équipe exploitation |
| Fournisseur cible | Azure / AWS / GCP à comparer ; aucun choix | Ayoub + Gémima + Omar + Aminata |
| Crédits Azure for Students | ND — éligibilité et solde à vérifier | Gémima |
| Machine / OS / CPU / RAM | ND — à relever sur l'hôte autorisé | Ayoub |
| Runtime et version | ND — à relever | Ayoub / Elias |
| Modèle(s), version(s), empreintes | ND — à relever et vérifier | Elias |
| Licence et droits d'utilisation | ND — preuve documentaire requise | Gémima / Aminata |
| Région, rétention, transferts | ND — à vérifier par service et fournisseur | Aminata / Gémima |
| Réseau, ports, comptes, secrets | Schéma réel à joindre | Ayoub |
| Trois scénarios de coût | ND — hypothèses et devis à produire | Gémima / Omar |
| Coût et plafond autorisé | Aucun budget autorisé par ce document | Gémima / Omar |
| Plan de repli et arrêt | À confirmer selon parcours retenu | Ayoub |

## 7. Portes de validation avant RCS-92 live

1. Le schéma réel et la cible sont documentés, comparés et approuvés.
2. Les droits, licences, régions, transferts et rétentions sont vérifiés pour chaque modèle et jeu de données.
3. Les secrets, interfaces réseau et journaux sont contrôlés ; les tests négatifs pertinents passent.
4. Le matériel et les limites de ressources sont connus.
5. Les trois scénarios de coût sont documentés ; le budget éventuel est explicitement autorisé. Aucun cloud payant ne doit être créé avant cette autorisation.
6. L'équipe autorise explicitement une recette locale, synthétique et non clinique.
7. Le commit et la configuration de la recette sont épinglés pour permettre la preuve RCS-92.
8. Le fournisseur et la région sont ratifiés collectivement ; crédits gratuits et conditions de sortie ne sont pas supposés acquis.

En cas d'absence d'une de ces validations, rester sur le parcours C et ne pas exécuter `--allow-live`.

## 8. Liens avec les autres tickets TP08

- RCS-92 : service local et preuve d'une inférence réelle, uniquement après les portes ci-dessus.
- RCS-93 : charge, avec deux paliers sur un environnement autorisé et des seuils définis avant mesure.
- RCS-94 : panne contrôlée, reprise, readiness et nouvelle inférence.
- RCS-95 : consolidation des preuves, coûts, sécurité et décision GO/NO-GO.
- RCS-66 / RCS-89 : exigences de sécurité, minimisation des traces et monitoring.

Une CI verte, un mock, un test HTTP ou une recette de l'application métier ne démontrent pas à eux seuls une inférence réelle, une capacité de charge ou une reprise du backend.

## 9. Décision collective — à compléter

| Rôle | Décision / réserves | Nom | Date | Référence de validation |
|---|---|---|---|---|
| Exploitation / topologie | En attente | Ayoub | — | — |
| Architecture / coûts | En attente | Gémima | — | — |
| Sécurité / métier | En attente | Aminata | — | — |
| Données / stockage | En attente | Omar | — | — |
| Service / preuve d'inférence | En attente | Elias | — | — |

**Statut final de ce document : BROUILLON — NON RATIFIÉ.** La mise à jour des champs ci-dessus et l'accord explicite de l'équipe sont requis avant de faire évoluer le statut de RCS-91 ou d'autoriser l'inférence live.

## 10. Précisions données / stockage et preuves RCS-93

- SQLite V1 (`sql/001_init_schema.sql`) reste la référence canonique de recette locale. La préproduction documentée utilise Neon PostgreSQL 16 et ses propres migrations applicatives ; elle n'utilise pas nécessairement le schéma expérimental #66. La cible logique PostgreSQL/JSONB et stockage objet est cohérente avec le cadrage du 24/11 ; le choix de fournisseur et l'adoption/migration du schéma V2 restent des décisions distinctes à ratifier.
- Les sorties de charge RCS-93 (`outputs/rcs93_load_*`, CSV par requête et résumé JSON) sont des artefacts de mesure minimisés : identifiant de fixture synthétique, stratégie, statuts HTTP, latences et métadonnées machine. Elles ne doivent contenir ni prompt, ni réponse, ni trace_id individuel.
- Ces sorties ne sont pas versionnées dans Git tant que la campagne, les seuils et les conditions d'exécution n'ont pas été ratifiés. Les résultats restent ND tant qu'aucune campagne autorisée n'a été exécutée.


## 11. Actualisation de la topologie constatée et arbitrage proposé — 12/12/2026

Contrôle en lecture seule de Render et du projet Neon associé à RoboCare ; aucun accès aux secrets ni aux données de la base, aucune modification de configuration.

| Composant | Configuration constatée | Limite de la preuve |
|---|---|---|
| Render | Web service Python, plan de service Free, Frankfurt, 1 instance, branche dev/governance-integration, auto-déploiement désactivé | Le domaine HTTPS est public au niveau réseau ; ne pas le présenter comme réseau cloud privé |
| Version Render | 9446d8a4f0ace10286d1cdd4f1ace89345aba7eb ; dernier déploiement LIVE terminé le 10/12/2026 à 12:25:27 CET | Ne couvre pas les nouvelles PR UX ; recette distante du nouveau HEAD non exécutée |
| Entrée et démarrage | /healthz ; scripts/run_rcs_render_preview.py | La configuration ne prouve pas l'absence de vulnérabilité ou la réussite de tous les parcours |
| Projet Neon RoboCare | PostgreSQL 16, AWS eu-central-1, fenêtre de restauration configurée de 21 600 s (6 h) | Métadonnées de projet uniquement : aucune nouvelle recette de connexion/restauration, aucun contrôle du contenu ou du coût |
| Modèle local TP08 | Service logiciel canonique #56 (HEAD `bbcb7c2784b710d71b40d080215ea475936afc06`, commit documentaire du 15/12/2026), Ollama loopback et fixtures synthétiques | CI du nouveau HEAD à confirmer ; aucun moteur live lancé |
| Cible cloud Azure/AWS/GCP | Aucun fournisseur cible ni budget ratifié | Pas de service cloud supplémentaire créé |

### 11.1. Deux périmètres indépendants

```mermaid
flowchart LR
  subgraph PRE["Préproduction existante — configuration et historique"]
    U["Navigateur / neuf métiers"] -->|HTTPS| R["Render Free Frankfurt / passerelle et API métier"]
    R --> P["Neon PostgreSQL 16 / eu-central-1"]
    R --> M["Médias de démonstration autorisés"]
  end
  subgraph LOCAL["TP08 — parcours A candidat, non activé"]
    S["Client smoke / fixture autorisée"] -->|loopback| A["API RCS-92"]
    A --> O["Ollama local, A/B épinglés"]
    A --> E["Preuves locales minimisées hors Git avant validation"]
  end
```

Le lien Render → Neon représente le périmètre de préproduction documenté dans les recettes antérieures ; la lecture actuelle des métadonnées des deux services ne constitue pas un nouveau test de connexion. Il n'existe pas dans cette décision de liaison publique autorisée entre Render et Ollama local.

```mermaid
flowchart LR
  UI["Frontend et identité vérifiée"] --> API["API métier / réseau et droits contrôlés"]
  API --> PG["PostgreSQL / JSONB cible"]
  SRC["Sources autorisées"] --> OBJ["Objet privé / Bronze"]
  OBJ --> Q["Validation / Silver"]
  Q --> GOLD["Gold / Parquet"]
  GOLD --> AI["Service IA isolé"]
  API --> AI
  AI --> HITL["Contrôles de sortie / revue humaine"]
  HITL --> API
  API --> MON["Métriques et traces minimisées"]
  AI --> MON
  PG --> BK["Sauvegarde / restauration vérifiée"]
```

Ce deuxième schéma décrit une **cible logique** sans fournisseur choisi, SKU, GPU, déploiement ou migration présumés.

### 11.2. Proposition soumise à ratification — architecture et coût

- Maintenir le MVP Render/Neon existant, sans nouveau forfait ni déploiement à ce stade ; vérifier les coûts et quotas réels avant tout changement. Le plan Free n'est pas une preuve de gratuité totale.
- Préférer le parcours A local CPU pour la preuve pédagogique, si les modèles et la machine sont autorisés et les critères de sécurité et coût sont satisfaits. Le service #56 est actuellement HTTP standard-library, pas FastAPI : cette divergence du parcours A décrit dans le sujet doit être acceptée explicitement ou corrigée avant de revendiquer une conformité stricte au TP08. Le réseau Docker et le placement de l'API sur l'hôte restent à vérifier.
- Pour A, la région d'un fournisseur distant est sans objet si le chemin d'exécution est intégralement local ; la localisation de la machine, des données, des artefacts et les éventuels téléchargements restent à documenter. L'arbitrage Azure/AWS/GCP relève de la cible future et non d'une obligation de créer un service cloud pour prouver A. Cette distinction clarifie les portes §7, sous réserve d'accord collectif.
- B reste non autorisé (GPU distant et dépenses) ; C reste le repli en l'absence d'une seule porte applicable. Aucun compte de crédit Azure, coût de GPU, seuil SLO ratifié ou droit de transfert n'est présumé acquis.
- Après accord : épingler SHA de l'API, versions/digests des modèles, preuves de droits et matériel, exécuter d'abord le contrat et les tests négatifs autorisés, puis seulement le smoke RCS-92, les deux paliers RCS-93 et la reprise RCS-94. RCS-95 consolide les mesures réelles et leurs limites.

Cette proposition de coordination ne remplace aucune signature du tableau §9. RCS-91 demeure NON RATIFIÉE ; aucune exécution live ni nouvelle dépense autorisée par cet ajout.

## 12. Arbitrage préparé pour la clôture du 15/12/2026

Réponse à la réserve de stockage d'Omar : trois périmètres explicitement séparés (§4 et §10). La préférence proposée est A local CPU si toutes les portes applicables sont levées, sinon C ; conserver Render/Neon pour la démonstration métier historique, sans coût nouveau. B/GPU distant et production clinique restent NO-GO. La recette Windows communiquée par Gémima a montré une génération applicative locale SmolLM2, route A, 3172 ms, avec réponse incohérente. Ce n'est pas le smoke canonique RCS-92, ni une validation qualité ou charge. Le contrôle CI du 15/12 sur ce document avant modification était 24/24. Aucun accord individuel n'est déduit des commentaires techniques. Les cinq décisions du §9 restent à signer par leurs auteurs ; aucun changement de statut, autorisation live ou choix fournisseur par ce document.
