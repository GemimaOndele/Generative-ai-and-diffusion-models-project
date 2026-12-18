# RCS-91 — Décision de topologie TP08

**Version de travail — 17/12/2026 (mise à jour sur `dev/platform-monitoring`, 5/5 avis favorables sous conditions en §9 : Aminata, Ayoub, Gémima, Omar, Elias). Ratification conditionnelle du Parcours A local ; portes techniques §7 toujours applicables.**  
Pilote Jira : Ayoub Manie. Contributions attendues : Omar (données/stockage), Gémima (arbitrage architecture/coûts), Aminata (sécurité et revue métier), Elias (service d'inférence).

Ce document prépare la décision demandée par le sujet TP08. Il ne constate pas une infrastructure cible déployée et ne vaut ni autorisation de dépense, ni autorisation de traitement de données, ni GO production. Conformément à la discipline scientifique du dépôt, chaque valeur chiffrée ou factuelle est qualifiée explicitement : **mesuré**, **calculé**, **estimé**, **hypothétique** ou **ND** (non disponible).

## 1. Décision initiale (historique, 12–15/12)

**État applicable au 17/12 :** Azure Container Apps France Central est le cloud principal de distribution SaaS académique ; Render/Neon reste le secours. Le parcours A local CPU est ratifié sous conditions à 5/5 (§9), avec repli C si une porte technique manque. Aucun GO live Azure, GPU ou clinique. Les comparatifs et états initiaux des sections suivantes sont conservés comme historique ; les décisions §9 prévalent.

**NO-GO pour l'inférence live et tout déploiement exposé tant que la topologie, les droits et les frontières de sécurité ne sont pas collectivement validés.**

Le cadrage de coordination des 12–15/12 propose de :
1. **Conserver Render Free / Neon PostgreSQL 16 pour la préproduction** applicative synthétique existante, sans nouvelle dépense ;
2. **Retenir le Parcours A (local CPU/Apple Silicon + Ollama sur `127.0.0.1`) sous conditions** pour la preuve pédagogique TP08 (`RCS-92` / `RCS-93` / `RCS-94`), avec le **Parcours C comme repli honnête** dès qu'une porte de validation manque ;
3. **Adopter une architecture hybride cible** découplant la détection critique rapide en local/edge (sans blocage sur la latence d'un LLM) de l'assistance documentaire Multi-LLM asynchrone sous validation humaine (HITL) ;
4. **Étudier Microsoft Azure en priorité** (avec vérification des conditions *Azure for Students*) face à **AWS** et **Google Cloud (GCP)** pour une éventuelle cible cloud future, **sans engagement ni dépense** à ce stade.

Le parcours B (GPU distant + vLLM + tunnel SSH) reste optionnel et **non autorisé** (exige budget, région, droits et autorisations distincts).

## 2. Comparaison des parcours TP08

| Critère | Parcours A — Local CPU / Apple Silicon (recommandé sous conditions) | Parcours B — GPU Cloud + vLLM + tunnel SSH (optionnel, non autorisé) | Parcours C — Repli NO-GO sans inférence live |
|---|---|---|---|
| Architecture | Service canonique PR #56 (`tools/rcs92_inference_service.py`, HTTP standard-library lié à `127.0.0.1:8080`, divergence vs FastAPI TP08 à acter) + Ollama local sur `127.0.0.1:11434` (et réseau Docker privé si conteneurisé) | VM Linux NVIDIA autorisée + moteur compatible vLLM sur port privé interne + accès exclusif par tunnel SSH chiffré ; aucun port d'inférence public | Tests unitaires/contrat (`FakeOrchestrator`), smoke sans `--allow-live` (readiness/NO-GO), démonstration explicitement simulée |
| Flux de données | Fixture synthétique versionnée (`experiments/tp04_cases.jsonl`, ex. `T01`) -> `POST /v1/generate` (`127.0.0.1:8080`) -> Ollama local (`127.0.0.1:11434`) -> réponse validée + métadonnées minimisées (`evidence/smoke.json`) | Fixture synthétique -> tunnel SSH -> API/vLLM sur VM distante -> retour chiffré. Exige vérification de résidence régionale, rétention et transfert hors poste | Aucune transmission vers un moteur d'inférence réel ; exécution locale ou CI uniquement |
| Administration et mises à jour | Maîtrise directe par l'équipe sur poste identifié ; versions/digests A et B épinglés (`sha256`), mise à jour manuelle tracée | Provisioning VM, durcissement OS/SSH, pilotes CUDA, rotation de clés, arrêt systématique hors séance pour éviter toute dérive de coût | Gestion 100 % Git/CI (`unittest`, `compileall`), aucune infra d'inférence à administrer |
| Localisation des prompts et logs | Prompts reconstruits côté serveur depuis les fixtures Git uniquement ; logs minimisés (route/méthode sur listes fermées, date uniquement) ; ni prompt, ni réponse, ni secret dans les logs ou `evidence/smoke.json` | Exige de prouver la désactivation de toute journalisation de prompts côté vLLM/cloud et la localisation régionale des disques/logs | Aucun prompt envoyé en inférence ; seuls les journaux CI/unitaires minimisés existent |
| Facturation / coût | **0 €** de facturation cloud (`calculé`, hors amortissement du poste personnel et électricité locale `ND` ; CodeCarbon mesure uniquement `local_compute`) | Facturation horaire VM GPU + stockage + trafic sortant + IP/réseau (**ND** sans devis horodaté ; risque de dépassement si VM non arrêtée) | **0 €** (`calculé`, ressources CI/poste existantes) |
| Plan de repli | Si Ollama indisponible, digest modifié ou porte §7 non levée -> bascule immédiate en Parcours C (`NO-GO` explicite) | Si quota GPU refusé, budget dépassé ou fuite potentielle -> arrêt/suppression immédiate de la VM et bascule Parcours A ou C | Maintien du `NO-GO` technique transparent ; documentation des blocages dans `RCS-95` |
| État | **Ratifié sous conditions au 17/12 (§9)** | **Option non autorisée (NO-GO)** | **Repli si une porte technique ou une autorisation manque** |

### 2.1. Contrat technique aligné sur la PR #56 (`RCS-92`) et la PR #53 (`deploy/render`)

Contrôle direct des sources canoniques :
- **Service local d'inférence `RCS-92` (PR #56, branche `dev/genai-diffusion-llm`, HEAD `bbcb7c2784b710d71b40d080215ea475936afc06`)** :
  - Implémentation : `tools/rcs92_inference_service.py` (serveur HTTP standard-library Python, et **non FastAPI** — écart documenté à accepter explicitement en séance ou à migrer ultérieurement).
  - Interfaces et ports par défaut (`mesuré` dans le code) :
    - API `RCS-92` : `http://127.0.0.1:8080` (`--host 127.0.0.1`, `--port 8080` ; hôte limité strictement à `127.0.0.1` / `localhost`, client smoke paramétrable via `RCS92_SERVICE_URL`, défaut `http://127.0.0.1:8080`).
    - Backend Ollama local : `http://127.0.0.1:11434` (`RCS92_OLLAMA_URL`, défaut `http://127.0.0.1:11434`, appels `/api/tags` et `/api/generate`, proxy environnement ignoré via `ProxyHandler({})`, redirections HTTP refusées, réponse backend plafonnée à `1 000 000` octets).
  - Endpoints et codes HTTP contractuels (`mesuré` dans le code) :
    - `GET /healthz` : HTTP `200` `{"status":"ok","service":"rcs92"}` (disponibilité du processus HTTP uniquement).
    - `GET /readyz` : HTTP `200` uniquement si l'activation, les droits, l'accès `/api/tags` et les digests exacts A/B sont valides ; sinon HTTP `503` avec `inference_mode=NO_GO` (cache interne de 2 s hors `/readyz` + revérification forcée avant `/readyz` et après chaque génération).
    - `POST /v1/generate` : accepte exclusivement `{"case_id", "strategy"}` (`strategy` ∈ `{mono_a, mono_b, v2}`, corps plafonné à `4096` octets, clés JSON dupliquées et corps tronqués rejetés, `MAX_OUTPUT_TOKENS = 64`, fixtures `sensitive` / `out_of_scope` dont `T10` refusées). Retourne `200` (succès vérifié), `409` (refus/abstention), `502` (erreur/génération incomplète) ou `503` (runtime non prêt ou digest modifié).
  - Variables d'environnement requises (`RCS92_*`, toutes hors Git ; `allow_paid_calls=False`, aucune variable de clé API fournisseur distante, `TP04_ALLOW_PAID_CALLS` non utilisé) :
    - Activation et transport : `RCS92_LIVE_INFERENCE_ENABLED=1`, `RCS92_DATA_AUTHORIZED=1`, `RCS92_OLLAMA_URL=http://127.0.0.1:11434`, `RCS92_SERVICE_URL=http://127.0.0.1:8080` (client `scripts/tp08_smoke.py`).
    - Modèle A : `RCS92_MODEL_A`, `RCS92_MODEL_A_VERSION`, `RCS92_MODEL_A_DIGEST` (`sha256:<64 hex>`), `RCS92_MODEL_A_LICENSE`, `RCS92_MODEL_A_RIGHTS_VERIFIED=1`.
    - Modèle B (digest obligatoirement distinct de A) : `RCS92_MODEL_B`, `RCS92_MODEL_B_VERSION`, `RCS92_MODEL_B_DIGEST` (`sha256:<64 hex>`), `RCS92_MODEL_B_LICENSE`, `RCS92_MODEL_B_RIGHTS_VERIFIED=1`.
- **Préproduction académique Render (`deploy/render/README.md`, PR #53, branche `dev/governance-integration`)** :
  - Web Service Python, plan Free, Frankfurt, 1 instance, auto-deploy désactivé. Build : `python -m compileall -q src scripts` ; Start : `python scripts/run_rcs_render_preview.py`.
  - Variables plateforme : `PORT`, `RENDER_EXTERNAL_HOSTNAME` ; health public minimal : `/healthz`.
  - Variables de sécurité (exclusivement dans Environment Render, jamais dans Git) : `RCS_RENDER_APPROVED=yes`, `RCS_RENDER_ACCESS_KEY` (43+ caractères aléatoires), `RCS_PREVIEW_PASSWORDS_JSON` (9 secrets uniques de 32+ caractères pour `admin`, `responsable`, `technicien`, `medecin`, `manipulateur`, `sage-femme`, `finance`, `achats`, `fournisseur`). Cookie signé `Secure`, `HttpOnly`, `SameSite=Strict`. Aucun disque ni base payants sur Render (SQLite/sessions/lake locaux Render éphémères au spin-down ; persistance documentée assurée par Neon PostgreSQL 16).

### 2.2. Relevé matériel réel de l'hôte candidat Parcours A (poste Ayoub Manie, 16/12/2026)

Relevé effectué en lecture seule sur le poste local (identifiants matériels uniques tels que numéro de série et UUID volontairement omis pour minimisation) :

| Caractéristique | Valeur relevée | Qualification | Impact pour le Parcours A |
|---|---|---|---|
| Machine / architecture | MacBook Pro (`Mac14,10`), Apple Silicon `arm64` | `mesuré` (`system_profiler`) | Architecture `arm64` native pour Ollama et conteneurs multi-arch |
| Puce / CPU | Apple M2 Pro — **12 cœurs CPU** (8 Performance + 4 Efficiency) | `mesuré` (`sysctl`, `system_profiler`) | Capacité CPU adaptée aux petits modèles quantifiés (1B–7B) |
| GPU intégré | Apple M2 Pro — **19 cœurs GPU** (Metal 4) | `mesuré` (`system_profiler`) | Accélération Metal disponible côté hôte macOS ; dans Docker Linux, exécution CPU uniquement |
| Mémoire unifiée (RAM) | **16 Go** (`17 179 869 184` octets) | `mesuré` (`sysctl -n hw.memsize`) | Compatible avec 2 petits modèles quantifiés (ex. Q4_K_M <= 4 Go chacun) chargés séquentiellement ; surveiller l'empreinte OS + IDE + Docker |
| Stockage disponible (`/`) | **112 GiB libres** sur 460 GiB | `mesuré` (`df -h /`) | Espace suffisant pour images Docker, poids modèles quantifiés et preuves locales |
| Système d'exploitation | **macOS 27.2.1** (`Build 26B131`, `arm64`) | `mesuré` (`sw_vers`) | Compatible Python 3.12, Docker Desktop et Ollama macOS |
| Python local | **Python 3.12.16** (`/opt/homebrew/opt/python@3.12/libexec/bin/python3`) ; `.venv` local avec **`requests 2.34.2`** | `mesuré` (`python3 --version`, `pip`) | Chaîne PR #56 vérifiée localement (22/22 tests unitaires `FakeOrchestrator` OK ; smoke à blanc sans `--allow-live` -> `/healthz=200`, `/readyz=503`, `NO_GO_TECHNIQUE`) |
| Docker / Compose | Docker Desktop installé (`/Applications/Docker.app`), CLI **Docker 29.8.2**, **Docker Compose v5.6.0** ; **démon arrêté au relevé** (`docker.sock` absent) | `mesuré` / ressources VM Docker `ND` | Démarrer Docker Desktop et relever CPU/RAM alloués au démon avant tout essai conteneurisé |
| Ollama et modèles locaux | **Ollama `0.40.22`** installé via Homebrew (`/opt/homebrew/bin/ollama`) ; écoute strictement liée à `127.0.0.1:11434` vérifiée, `GET /api/tags` relevé, puis démon arrêté proprement. **Deux modèles A/B pré-téléchargés** sur le Mac M2 Pro : `qwen2.5:0.5b` (`Q4_K_M`, Apache-2.0, `sha256:a8b0c51577010a279d933d14c2a8ab4b268079d44c5c8830c0a93900f1827c67`) et `smollm2:135m` (`F16`, Apache-2.0, `sha256:9077fe9d2ae1a4a41a868836b56b8163731a8fe16621397028c2c76f838c6907`) ; **aucune inférence live exécutée** | `mesuré` (version, loopback, tags et digests locaux ; relevé du 18/12/2026) | Runtime et poids disponibles pour la recette locale ; démarrer Ollama et contrôler à nouveau l’écoute/digests uniquement après les autorisations RCS-91 et l’accord de campagne |

## 3. Comparaison des hébergements — étude sans engagement

Le cadrage du 12/12 demande de conserver **Render Free / Neon** pour la préproduction et de comparer **Microsoft Azure (option prioritaire, avec vérification d'Azure for Students)** face à **AWS** et **Google Cloud (GCP)** pour une éventuelle cible future. **Aucun fournisseur cloud cible n'est sélectionné et aucune ressource payante n'est créée.** Les pages officielles suivantes servent uniquement de points d'entrée ; elles ne constituent ni un devis ni une preuve d'éligibilité à un programme gratuit.

Références officielles consultées comme points de départ (conditions et tarifs à revérifier au moment du chiffrage) :
- Azure for Students : https://azure.microsoft.com/fr-fr/free/students/
- AWS Free Tier : https://aws.amazon.com/free/
- Google Cloud Free : https://cloud.google.com/free

### 3.1. Synthèse comparative — Préproduction actuelle vs Cloud cible (Azure prioritaire vs AWS vs GCP)

| Dimension | Préproduction actuelle (Render Free + Neon) | Microsoft Azure (**option prioritaire**) | AWS (comparateur) | Google Cloud — GCP (comparateur) |
|---|---|---|---|---|
| Statut dans le projet | **Maintien proposé en préproduction** (démonstration synthétique, sans nouvelle dépense) | **Priorité d'étude cible**, non approuvée | Comparateur cloud, non approuvé | Comparateur cloud, non approuvé |
| Hébergement conteneurs | Render Web Service Python (Free, 1 instance, veille/spin-down, pas de réseau privé) | **Azure Container Apps** (managé, scale-to-zero possible, révisions) ou AKS (si orchestration avancée justifiée) | **Amazon ECS on Fargate** ou AWS App Runner | **Cloud Run** (managé, scale-to-zero, révisions) ou GKE |
| Base PostgreSQL | **Neon PostgreSQL 16** (managé, `eu-central-1`, restauration 6 h configurée) | **Azure Database for PostgreSQL – Flexible Server** (JSONB, PITR, haute dispo optionnelle) | **Amazon RDS for PostgreSQL** (ou Aurora PostgreSQL) | **Cloud SQL for PostgreSQL** |
| Stockage objet multimodal (Bronze / Silver / Gold) | Éphémère sur Render Free (pas de disque payant ; médias de démo limités) | **Azure Blob Storage** (conteneurs privés, immutabilité WORM/lifecycle, tiers Cool/Archive) | **Amazon S3** (buckets privés, Object Lock, règles de cycle de vie) | **Google Cloud Storage** (buckets privés, retention policy, lifecycle) |
| Service IA séparé (CPU/GPU ou API) | **Aucun service IA live RCS-92** (pas de lien public vers Ollama local) | Azure Container Apps (CPU ou GPU dédiés selon région/quota), Azure ML ou Azure AI Foundry (API managée sous budget) | EC2 GPU (familles G5/G6), SageMaker ou Amazon Bedrock (API managée sous budget) | Cloud Run GPU / Compute Engine (L4/T4) ou Vertex AI (API managée sous budget) |
| IAM et gestion des secrets | `RCS_RENDER_ACCESS_KEY` + `RCS_PREVIEW_PASSWORDS_JSON` en variables Render ; RBAC applicatif 9 rôles | **Microsoft Entra ID** + Managed Identities (sans secret statique inter-services) + **Azure Key Vault** (rotation, audit) | **AWS IAM** (rôles temporaires STS) + **AWS Secrets Manager** / Parameter Store | **Cloud IAM** + Workload Identity + **Secret Manager** |
| Réseau privé et contrôle des sorties | **Domaine HTTPS public** (non privé ; protégé par clé + cookie signé + RBAC) | **Azure VNet**, sous-réseaux privés, **Private Endpoints** (PostgreSQL/Blob/Key Vault), NSG et contrôle egress (NAT/Firewall) | **Amazon VPC**, sous-réseaux privés, **AWS PrivateLink** / VPC Endpoints, Security Groups, NAT Gateway | **Google VPC**, **Private Service Connect**, Serverless VPC Access, pare-feu egress |
| Observabilité et journaux minimisés | Logs Render de base (rétention limitée Free) ; aucune télémétrie avancée | **Azure Monitor**, Log Analytics Workspace, Application Insights (alertes, filtres anti-PII, rétention configurable) | **Amazon CloudWatch** (Logs/Metrics/Alarms) + AWS X-Ray | **Cloud Monitoring**, Cloud Logging (filtres d'exclusion), Cloud Trace |
| Sauvegarde, restauration et rollback | Neon PITR 6 h (non testé lors du relevé) ; rollback Render par redéploiement commit + suspension/révocation secrets | PITR PostgreSQL Flexible Server (7–35 j), redondance ZRS/GRS Blob, rollback natif par révision Container Apps | Snapshots/PITR RDS, versioning S3, déploiement blue/green ECS | Backups automatisés + PITR Cloud SQL, versioning GCS, rollback par révision Cloud Run |
| Régions UE et résidence | Render **Frankfurt** (DE) + Neon **AWS `eu-central-1`** (Francfort, DE) — `mesuré` | **France Central** (Paris) ou **West Europe** (Pays-Bas) ; résidence UE contractuelle à vérifier par service IA | **`eu-west-3`** (Paris) ou **`eu-central-1`** (Francfort) | **`europe-west9`** (Paris) ou **`europe-west1`** (Belgique) |
| Crédits / Free Tier et quotas | Plan Free partagé (limites bande passante/build/veille à revalider ; gratuité totale non garantie) | **Azure for Students** : crédit étudiant temporaire à vérifier (**solde réel = `ND`**), sans carte bancaire selon conditions du programme ; **quotas GPU souvent à 0 par défaut** (demande explicite requise) et expiration à anticiper | AWS Free Tier (durée/plafonds limités, carte bancaire requise, quotas GPU soumis à approbation) | GCP Free Tier + crédits temporaires d'essai (carte bancaire requise, expiration fixe, quotas GPU soumis à approbation) |
| Points de vigilance pour RoboCare | Acceptable uniquement pour démo/préprod synthétique ; impropre à une charge cible ou à un réseau privé | Très cohérent avec l'écosystème académique (Azure for Students) et `France Central`, mais vérifier le coût réel post-crédit et les quotas GPU/Private Endpoints | Écosystème mature et finement granulaire, mais coût NAT Gateway/PrivateLink et courbe IAM à maîtriser | Cloud Run très agile pour API stateless, mais vérifier le coût Cloud SQL + egress + disponibilité GPU UE |

### 3.2. Scénarios de dimensionnement et de coût (S1, S2, S3)

Les trois scénarios ci-dessous définissent des **profils de dimensionnement explicites** afin de préparer un chiffrage comparable entre fournisseurs. Chaque valeur est qualifiée (`mesuré`, `calculé`, `estimé`, `hypothétique`, `ND`). **Aucun montant tarifaire cloud n'est publié comme devis réel tant que la région, les SKU, les quotas et les tarifs officiels horodatés n'ont pas été vérifiés.**

| Paramètre | S1 — Démonstration / TP08 local (Parcours A) | S2 — Préproduction académique | S3 — Charge cible (multi-équipes, hors clinique) |
|---|---|---|---|
| Périmètre technique | Poste local Ayoub (Apple M2 Pro, 16 Go RAM) + `RCS-92` loopback + Ollama local | Actuel : Render Free + Neon PostgreSQL 16 (sans LLM live) ; comparatif cible légère Azure/AWS/GCP | Architecture hybride cible cloud managée (API + PostgreSQL/JSONB + Objet + Service IA isolé) |
| Utilisateurs simultanés | **1–2** (`estimé`, opérateur + relecteur en séance) | **3–9** (`estimé`, aligné sur les 9 profils métier Render `mesuré`) | **20–50** (`hypothétique`, équipe biomédicale + ateliers) |
| Requêtes IA / jour | **20–50** (`estimé` ; protocole RCS-93 = 12 + 18 = **30** requêtes/campagne `calculé`) | **0** actuellement sur Render (`mesuré`) ; **50–150** si assistant IA isolé activé (`hypothétique`) | **500–2 000** (`hypothétique`, soit **15 000–60 000** req/mois `calculé` sur 30 j) |
| Tokens moyens entrée / sortie | **250–400** entrée (`estimé`) / **<= 64** sortie (`mesuré`, plafond `MAX_OUTPUT_TOKENS=64` PR #56) | **400–800** entrée / **64–256** sortie (`hypothétique`) | **600–1 200** entrée / **150–400** sortie (`hypothétique`, soit **11,25–96 M** tokens/mois `calculé`) |
| Heures de calcul / mois | **10–20 h/mois** (`estimé`, exécutions ponctuelles en séance) | **120–240 h actives** (`estimé`) ou **730 h** avec mise en veille Render Free (`calculé`) | **730 h/mois** en continu 24/7 (`calculé` = 24 × 30,4 j) |
| Stockage objet / base / logs | **< 500 Mo** artefacts/logs (`estimé`) + poids modèles locaux (`ND` selon choix A/B) | **2–10 Go** (`estimé`, médias synthétiques + BDD Neon + logs minimisés) | **50–250 Go** (`hypothétique`, couches Bronze/Silver/Gold + Parquet + sauvegardes PITR) |
| Région et résidence | Local France sur poste autorisé (`mesuré`), zéro transfert externe pendant inférence | EU : Frankfurt / `eu-central-1` (`mesuré` pour Render/Neon) ; `France Central` / `West Europe` proposé en cible | UE obligatoire (`France Central` / `eu-west-3` / `europe-west9`, `hypothétique` à ratifier) |
| GPU ou API externe | **Aucun** — CPU/Apple Silicon local uniquement (`allow_paid_calls=False`, `mesuré`) | **Aucun actuellement** (`mesuré`) ; en cible S2 : CPU dédié ou API plafonnée à arbitrer (`ND`) | Service IA isolé dédié (GPU managé ou API EU sous contrat et budget distincts, `ND`) |
| Coût mensuel (compute + réseau + stockage + observabilité) | **0 €** de facturation cloud (`calculé`) ; électricité locale et amortissement poste = **`ND`** (CodeCarbon = `local_compute` uniquement) | Render Free/Neon = **0 €** hors dépassement éventuel (`estimé`, dépassements = **`ND`**) ; équivalent cloud managé = **`ND`** | **`ND`** (devis officiel horodaté requis par fournisseur/SKU avant tout arbitrage ; inclure calcul, BDD, objet, egress, logs, sauvegardes, secrets) |
| Plafond budgétaire autorisé | **0 €** (`mesuré`, aucune dépense autorisée) | **0 €** (`mesuré`, aucune dépense autorisée) | **Aucun (`ND`)** — hors périmètre TP08 |

Pour chaque fournisseur, le chiffrage final (consolidé avec `tools/rcs90_finops.py` de `RCS-90`, qui distingue dépenses réelles, prévisions et temps humain) devra inclure : calcul CPU/GPU ou API, stockage, trafic sortant (egress), base de données, sauvegardes, observabilité, gestion des secrets/identité et coût après expiration des crédits. **Ne jamais assimiler un crédit promotionnel (ex. Azure for Students) à un service durablement gratuit.** Conformément à la frontière CodeCarbon du dépôt, aucune consommation électrique cloud distante n'est déduite de la latence (`energy_kwh_status = "ND"` pour tout appel distant).

### 3.3. Étude « Domaine personnalisé HTTPS à 0 € » (demande coordination, 17/12/2026)

Pour répondre à la demande de la coordination (Gémima) visant à disposer d'une URL personnalisée HTTPS sur l'instance Azure Container Apps sans engager de nouvelle dépense :

| Dimension | Constat factuel | Qualification & vigilance |
|---|---|---|
| **Certificat TLS Azure Container Apps** | Azure Container Apps propose des **certificats managés gratuits** (émission et renouvellement automatiques en HTTPS) après preuve de propriété DNS par enregistrements **`CNAME`** (vers le FQDN `*.azurecontainerapps.io`) et **`TXT` `asuid.<sous-domaine>`** (identifiant de vérification de l'environnement). | **0 €** côté certificat Azure (`calculé` selon offre managée standard ; absence de surcoût à reconfirmer sur la facture/portail avant activation). |
| **Nom de domaine à 0 € — Option 1 : GitHub Student Developer Pack** | Obtention d'un domaine personnalisé gratuit **pendant 1 an** via les partenaires étudiants (ex. Namecheap `.me`, Name.com, `.tech`) sans dépense immédiate. | **0 € la 1re année** (`estimé`, éligibilité individuelle **`ND`**) ; **ne pas confondre avantage étudiant temporaire et gratuité définitive** : renouvellement payant après 12 mois à anticiper (ou résiliation/non-renouvellement programmé). |
| **Nom de domaine à 0 € — Option 2 : DNS dynamique gratuit** | Sous-domaine gratuit chez un fournisseur DDNS / communautaire (type `duckdns.org`, `eu.org`). | **0 €** (`estimé`), mais **moins adapté au cadre hospitalier** (image peu institutionnelle, dépendance à un tiers non contractuel, risque de filtrage pare-feu/proxy d'établissement). |
| **Contrainte applicative constatée** | Dans `src/rcs/render_gateway.py` (`make_azure_gateway`, lignes 44–53) et `scripts/run_rcs_render_preview.py`, la passerelle impose une regex stricte `*.azurecontainerapps.io` sur `CONTAINER_APP_ENV_DNS_SUFFIX`, puis `_managed_gateway` (ligne 154) rejette en **`403 Forbidden`** toute requête dont `HTTP_HOST` ou `HTTP_ORIGIN` ne correspond pas exactement à cet hôte. | **`mesuré`** dans le code courant (`16558dd`). Une bascule DNS seule rendrait le domaine personnalisé inopérant (`403`) sans évolution explicite de validation *exact-origin* et tests associés (`tests/test_rcs_azure_gateway.py`). |

**Arbitrage retenu : report après soutenance.** Par respect du gel fonctionnel avant soutenance et afin de préserver la stabilité vérifiée de l'instance Azure (`robocare-sentinel.redcoast-3909ee01.francecentral.azurecontainerapps.io`, 9/9 profils authentifiés et persistance Neon vérifiés), aucune modification de `src/rcs/render_gateway.py` ni ajout DNS n'est engagé avant la soutenance. L'évolution *exact-origin* opt-in pour domaine personnalisé HTTPS est différée en incrément post-soutenance (hors budget nouveau).

## 4. Architecture hybride cible à instruire

Pour répondre à l'exigence métier et pédagogique (ne jamais bloquer la détection d'anomalies critiques sur la latence d'un LLM tout en conservant une préproduction fonctionnelle et une trajectoire cloud maîtrisée), l'architecture repose sur **trois plans découplés** :

1. **Plan 1 — Voie critique rapide locale / edge (détection sans latence LLM)** :
   - Les règles métier validées et les modèles spécialisés (baseline ML / J1 diffusion hors chemin synchrone bloquant) évaluent les mesures/signaux en local/edge.
   - L'état d'alerte 4 niveaux (`vert` normal documenté, `orange` anomalie à examiner, `rouge` critique selon règle validée, `gris` inconnu/incomplet) est produit immédiatement, **même si le service LLM est lent ou en `HTTP 503`**.
   - **Sécurité biomédicale** : aucune commande automatique, configuration ou réparation sur un équipement médical réel ; toute validation/rejet d'alerte ou ouverture d'intervention impose une **validation humaine (HITL)** tracée dans `audit`.
2. **Plan 2 — Préproduction applicative actuelle (maintenue sans dépense nouvelle)** :
   - **Render Free (Frankfurt) + Neon PostgreSQL 16 (`eu-central-1`)** hébergent le démonstrateur applicatif synthétique 9 profils.
   - Périmètre strictement indépendant du service local `RCS-92` (aucun pont public entre Render et Ollama local).
3. **Plan 3 — Voie documentaire Multi-LLM asynchrone et Cible Cloud structurée (Azure prioritaire à chiffrer)** :
   - L'assistant Multi-LLM (J2) est isolé dans un service IA séparé, invoqué de façon asynchrone ou à la demande avec timeout, abstention explicite et revue humaine (HITL).
   - Composants minimaux à couvrir dans la comparaison cloud sans présumer de leur création :
     - API métier conteneurisée ;
     - PostgreSQL/JSONB managé (distinct de la base de préproduction Neon) ;
     - stockage objet privé pour artefacts multimodaux autorisés (couches logiques Bronze -> Silver/quarantaine -> Gold/Parquet) ;
     - service IA séparé (CPU/GPU privé ou API externe sous budget et autorisation) ;
     - identité et gestion des rôles (IAM / RBAC) ;
     - gestionnaire de secrets hors dépôt et rotation ;
     - réseau privé, segmentation et contrôle strict des sorties (egress) ;
     - observabilité, métriques et journaux minimisés (sans prompt/réponse/PHI) ;
     - sauvegardes, restauration PITR testée et procédure de rollback.

```mermaid
flowchart TB
  subgraph EDGE["Plan 1 — Voie critique rapide locale / edge (sans blocage LLM)"]
    SIG["Flux télémétrie autorisés / fixtures synthétiques"] --> DET["Règles métier + modèles spécialisés (ML / J1)"]
    DET --> ALERT["État 4 niveaux (vert/orange/rouge/gris) — latence faible"]
    ALERT --> HITL1["Validation humaine obligatoire (HITL) — aucune commande machine"]
  end

  subgraph PREPROD["Plan 2 — Préproduction existante (maintenue)"]
    U["Navigateur / 9 profils métier"] -->|HTTPS + clé + cookie signé| R["Render Free Frankfurt / API métier"]
    R --> NEON["Neon PostgreSQL 16 (eu-central-1, PITR 6 h)"]
  end

  subgraph CLOUD["Plan 3 — Architecture hybride cible (Azure prioritaire à comparer AWS/GCP)"]
    API["API métier conteneurisée (réseau privé + IAM/RBAC)"] --> PG["PostgreSQL / JSONB managé"]
    API --> OBJ["Stockage objet privé (Bronze / Silver / Gold-Parquet)"]
    API -.->|Appel asynchrone non bloquant| AI["Service IA isolé (J2 Multi-LLM CPU/GPU ou API EU)"]
    AI --> HITL2["Contrôles de sortie / abstention / HITL"]
    HITL2 --> API
    API --> SEC["Secrets managés + Observabilité minimisée + Backup/Rollback"]
    AI --> SEC
  end

  HITL1 -.->|Enrichissement documentaire optionnel| API
```

Le schéma réel et la cible restent explicitement distincts : **SQLite V1** (`sql/001_init_schema.sql`) est la référence canonique de recette locale ; **PostgreSQL 16 (Neon)** est le moteur de préproduction documenté ; **PostgreSQL/JSONB + stockage objet** constituent la cible logique proposée. Le schéma PostgreSQL V2 (#66) est une proposition additive distincte, techniquement approuvée sur le HEAD `0bcdf6a` par Elias, mais dont l'adoption et la migration ne sont pas ratifiées.

## 5. Frontières de sécurité minimales, checklist et SLO proposés

### 5.1. Checklist de sécurité vérifiable

| Exigence de sécurité | Mesure technique attendue | État au 16/12/2026 | Preuve / vérification requise |
|---|---|---|---|
| API locale uniquement en loopback | Liaison stricte sur `127.0.0.1:8080` (`tools/rcs92_inference_service.py`), validation exacte `Host` et `Origin` loopback, rejet IP non loopback | **Vérifié (code & CI #56)** | Tests unitaires `test_rcs92_inference_service.py` + contrôle `netstat`/`lsof` sur hôte au lancement |
| Aucun port d'inférence public | Ollama limité à `127.0.0.1:11434` ; réseau Docker interne privé si conteneurisé (`ports` non publiés sur `0.0.0.0`) ; pour B, tunnel SSH obligatoire | **Vérifié (code #56) / À contrôler sur hôte** | Audit `docker compose` / ports ouverts avant tout smoke live |
| Transport backend durci | `ProxyHandler({})` (ignore proxy env), refus redirections HTTP, rejet URL non loopback, réponse backend plafonnée à `1 Mo` | **Vérifié (code & CI #56)** | Tests négatifs PR #56 (HEAD `bbcb7c2`) |
| Durcissement requêtes HTTP | Liste blanche stricte `{case_id, strategy}`, `MAX_BODY = 4096` octets, rejet clés JSON dupliquées et corps tronqués, refus fixtures `sensitive`/`out_of_scope` (`T10`) | **Vérifié (code & CI #56)** | Tests de régression socket réel PR #56 |
| Secrets et `.env` hors Git | Aucun fichier `.env`, clé API ou mot de passe dans Git ; variables `RCS92_*` en session locale uniquement ; secrets Render dans Environment Render | **Vérifié (dépôt & #53)** | Contrôle `.gitignore` + revue diff avant tout commit |
| Minimisation des logs et preuves | Routes/méthodes normalisées sur listes fermées ; ni prompt, ni réponse, ni secret, ni PHI/PII dans logs, `evidence/smoke.json` ou `outputs/rcs93_load_*` | **Vérifié (code #56 & #74)** | Revue de `evidence/smoke.json` et des CSV/JSON RCS-93 avant publication |
| Intégrité et droits des modèles A/B | Deux modèles A/B pré-téléchargés sur l’hôte candidat, licences Apache-2.0 et digests locaux distincts relevés (§6) ; `version` + `sha256` distincts, `RIGHTS_VERIFIED=1`, revérification des digests avant `/readyz` et après chaque génération | **Empreintes locales vérifiées ; droits formels d’usage et inférence live encore à autoriser/consigner** | Vérifier les variables `RCS92_MODEL_*`, les droits et les digests au démarrage ; aucune preuve de génération live tant que les portes §7 ne sont pas levées |
| Sécurité biomédicale & données | Données synthétiques/fictives uniquement ; HITL obligatoire ; aucune commande automatique d'équipement médical réel ; pas de données patient (PHI/PII) | **En vigueur (règle globale)** | Revue sécurité/métier Aminata (§9) |
| Isolation cloud cible (si validée) | Réseau privé (VNet/VPC), Private Endpoints, IAM moindre privilège, coffre à secrets, contrôle egress, chiffrement au repos/transit, procédure de suppression | **Cible à auditer avant création** | Revue d'architecture et budget approuvé avant toute création cloud |
| Arrêt immédiat et plan de repli | Arrêt immédiat du processus Ollama/`RCS-92` en cas de fuite, exposition réseau ou mismatch de digest -> bascule Parcours C ; sur Render : suspension service + révocation secrets | **Procédure documentée (`RCS-94`, #53)** | Exécution sur incident ou exercice contrôlé `RCS-94` |

### 5.2. SLO proposés (candidats à ratifier AVANT campagnes RCS-93 / RCS-94)

**Statut : PROPOSITIONS CANDIDATES — NON RATIFIÉES.** Conformément à `docs/64_rcs93_tp08_load_test_protocol.md` et `docs/incident_runbook.md`, les seuils doivent être figés et validés collectivement *avant* toute mesure live. Deux petits paliers (12 et 18 requêtes) servent de vérification de capacité pédagogique et **ne prouvent pas un SLO de production hospitalière**.

| Périmètre | Indicateur (SLI) | Objectif proposé (SLO candidat) | Qualification | Méthode de mesure / limite |
|---|---|---|---|---|
| Plan 1 — Détection critique locale/edge (hors LLM) | Latence de détection règles/ML locale (p95) | **< 500 ms** ; indépendance totale vis-à-vis de `/readyz` LLM | `hypothétique` (à ratifier) | Bench local sur fixtures autorisées ; jamais bloqué par une panne LLM |
| Parcours A — Disponibilité API (`RCS-92`) | Disponibilité `GET /healthz` pendant la campagne | **100 %** (`HTTP 200`, hors arrêt volontaire API) | `hypothétique` (à ratifier) | Vérifié avant/pendant/après `scripts/tp08_smoke.py` et `tp08_load_test.py` |
| Parcours A — Fiabilité readiness (`RCS-94`) | Détection de panne backend Ollama sur `GET /readyz` | **100 %** de `HTTP 503` tant qu'Ollama est arrêté ; `0` génération classée succès avant retour `200` | `hypothétique` (à ratifier) | Exercice de panne contrôlée `RCS-94` (`docs/incident_runbook.md`) |
| Parcours A — Taux d'erreur en charge (`RCS-93`) | Erreurs `5xx`, timeouts ou mismatch de digest aux paliers 1 (c=1, N=12) et 2 (c=3, N=18) | **0 %** d'erreur sur `T01` (toute erreur / perte readiness / mismatch digest = `NO-GO` du palier) | `hypothétique` (à ratifier) | `scripts/tp08_load_test.py` (CSV par requête + JSON agrégé) |
| Parcours A — Latence bout-en-bout (`http_elapsed_ms`, `RCS-93`) | p95 `http_elapsed_ms` (client smoke/load, `MAX_OUTPUT_TOKENS=64`) sur MacBook Pro M2 Pro 16 Go | Palier 1 (c=1) : **<= 15 000 ms** ; Palier 2 (c=3) : **<= 35 000 ms** | `hypothétique` (à ajuster après choix des modèles A/B) | p95 sur N=12 / N=18 est indicatif uniquement ; distinguer `latency_ms` orchestrateur et `http_elapsed_ms` |
| Parcours A — Reprise après panne (`RTO`, `RCS-94`) | Délai entre redémarrage d'Ollama et retour `GET /readyz = 200` suivi d'une génération `T01` valide | **<= 60 s** | `hypothétique` (à ratifier avant essai) | Chronométrage horodaté UTC consigné dans la preuve `RCS-94` |
| Résilience données (`RPO`) | Perte maximale de données tolérée | TP08 local (fixtures Git) : **RPO = 0** (`calculé`) ; Préprod Neon : fenêtre PITR configurée **6 h** (`mesuré`, test de restauration **`ND`**) | `calculé` / `mesuré` / `ND` | Restauration réelle à tester avant toute utilisation au-delà de la préprod synthétique |
| Cible cloud future (S2 / S3, hors TP08) | Disponibilité API métier / p95 CRUD / RTO BDD managée | Disponibilité >= **99,5 %** (S2) à **99,9 %** (S3) ; p95 API CRUD **< 300 ms** ; RTO **< 15 min** ; RPO **< 5 min** (PITR) | `hypothétique` (hors TP08) | À réviser et contractualiser seulement si une cible cloud est financée et validée |

## 6. Éléments à renseigner par l'équipe

| Élément | Valeur constatée au 17/12/2026 | Qualification | Responsable / validation |
|---|---|---|---|
| Parcours retenu A/B/C | Préférence proposée : **A** sous conditions (repli **C**) ; **5/5 avis favorables sous conditions en §9 (Aminata, Ayoub, Gémima, Omar, Elias)** ; Parcours A local retenu sous conditions | Ratification conditionnelle (5/5) | Ayoub + Aminata + Gémima (accord confirmé) + Omar (Jira #11035) + Elias |
| Préproduction et miroir académique | **Render Free (Frankfurt) / Neon PostgreSQL 16 (`eu-central-1`)** maintenu intact en solution de secours ; miroir académique **Azure Container Apps (`rg-robocare-sentinel`, `cae-robocare-sentinel`, `France Central`)** + branche Neon `rcs-azure-demo` vérifié en reprise (`18 522 ms` retour API authentifiée + persistance préférence `37` retrouvée après redémarrage puis restaurée à `80`, version antérieure) | `mesuré` (métadonnées & test opérateur 17/12) | Équipe exploitation |
| Fournisseur cible | **Azure** (option prioritaire : réutilisation exclusive de `rg-robocare-sentinel` en `France Central`, sans seconde infrastructure ni dépense nouvelle ; déploiement CI/CD opt-in non activé) vs **AWS** vs **GCP** ; **aucun choix production ratifié** | Étude sans engagement | Ayoub + Gémima + Omar + Aminata |
| Crédits Azure for Students | **ND** — éligibilité, solde exact et date d'expiration à vérifier avant chiffrage (quota GPU A100 constaté à `0`, aucun passage pay-as-you-go autorisé) | `ND` / `mesuré` (quota GPU = 0) | Gémima |
| Machine / OS / CPU / RAM (hôte candidat A) | **MacBook Pro (`Mac14,10`), Apple M2 Pro (12 cœurs CPU / 19 cœurs GPU), 16 Go RAM unifiée, 112 GiB libres, macOS 27.2.1 (`arm64`)** | `mesuré` (16/12/2026) | Ayoub |
| Runtime et version (hôte candidat A & CI) | Hôte A : **Python 3.12.16** + `.venv` (`requests 2.34.2`, 22/22 tests PR #56 & dry-run `NO_GO_TECHNIQUE` OK), **Ollama `0.40.22`** (écoute loopback stricte `127.0.0.1:11434` vérifiée via `lsof` le 18/12/2026, 2 modèles A/B pré-téléchargés puis démon arrêté, 0 inférence live), **Docker 29.8.2 / Compose v5.6.0** (démon arrêté, allocation VM `ND`). CI isolée **`50036240117`** (17/12) : runner CPU Ubuntu 24.04, Python 3.11, PyTorch 2.8.0, service `c2a93e5` en loopback (`#74` fusionnée dans `#56` sur `dev/genai-diffusion-llm`) | `mesuré` / `ND` | Ayoub / Elias |
| Modèle(s), version(s), empreintes | Essai CI CPU loopback isolé `50036240117` (`evidence/rcs92/50036240117/smoke.json`) : `HuggingFaceTB/SmolLM2-135M-Instruct` (rév. `12fd25f77366fa6b3b4b768ec3050bf629380bac`, SHA `5af571cbf074e6d21a03528d2330792e532ca608f24ac70a143f6b369968ab8c`, `3 992,117 ms`, `exact_match_fixture=false`) et `Qwen/Qwen2.5-0.5B-Instruct` (rév. `eaa56b503cc0a8a4d15de1dd8bd2a7e95a716be2`, SHA `fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe`, `6 278,6 ms`, `exact_match_fixture=true`). **Choix Elias pour le prochain essai contrôlé : Qwen = A ; SmolLM2 = B comparateur.** Une seule génération CI par modèle ; pas un benchmark gelé. **Empreintes Ollama locales pré-épinglées sur l'hôte candidat A (18/12/2026, `GET http://127.0.0.1:11434/api/tags`, `lsof` loopback strict puis `ollama serve` arrêté)** : **Modèle A = `qwen2.5:0.5b`** (`Apache-2.0`, GGUF `Q4_K_M`, 397 Mo, `sha256:a8b0c51577010a279d933d14c2a8ab4b268079d44c5c8830c0a93900f1827c67`) et **Modèle B = `smollm2:135m`** (`Apache-2.0`, GGUF `F16`, 270 Mo, `sha256:9077fe9d2ae1a4a41a868836b56b8163731a8fe16621397028c2c76f838c6907`) — digests distincts vérifiés ; **aucune inférence live (`--allow-live`) n'est lancée tant que la PR #56 reste en Draft et que les seuils SLO §5.2 ne sont pas ratifiés**. Azure : aucun modèle actif attesté ; LFM2-350M du code de l'assistant hébergé est distinct du service RCS-92 local. | `mesuré` (CI isolée & digests Ollama locaux hôte A) / `ND` (inférence live hôte A et Azure live) | Elias / Ayoub |
| Licence et droits d'utilisation | **`Apache-2.0`** constatée pour `SmolLM2-135M-Instruct` et `Qwen2.5-0.5B-Instruct` dans `evidence/rcs92/50036240117/smoke.json` ; validation formelle des droits pour la recette locale (`RCS92_MODEL_*_RIGHTS_VERIFIED=1`) et des jeux de données encore requise | `mesuré` (licences CI) / En attente | Gémima / Aminata / Elias |
| Région, rétention, transferts | Parcours A : local France (zéro transfert live) ; Secours Render/Neon : DE (`Frankfurt`/`eu-central-1`) ; Miroir académique Azure : **`France Central`** ; Cloud cible : **UE à ratifier** | `mesuré` / En attente | Aminata / Gémima |
| Réseau, ports, comptes, secrets | Loopback `127.0.0.1:8080` (`RCS-92`), `127.0.0.1:11434` (Ollama), 13 variables `RCS92_*` hors Git ; Render & Azure : HTTPS exact-origin + `RCS_RENDER_ACCESS_KEY` + 9 comptes privés (§2.1 et §4) ; CI/CD Azure OIDC sans secret statique, opt-in `RCS_AZURE_DEPLOY_ENABLED` désactivé | `mesuré` (code/config) | Ayoub |
| Trois scénarios de dimensionnement et coût | Profils S1/S2/S3 documentés (§3.2) ; coûts cloud managés = **ND** (devis horodatés à produire) | `estimé` / `hypothétique` / `ND` | Ayoub + Gémima + Omar |
| Coût et plafond autorisé | **0 €** (aucun budget ni dépense nouvelle autorisés par ce document) | `mesuré` | Gémima / Omar |
| Plan de repli et arrêt | Bascule Parcours C (`NO-GO`) + arrêt processus Ollama/`RCS-92` (§2, §5.1) ; secours Render/Neon intact ; Azure : rollback par digest immuable + suspension/révocation secrets (`deploy/azure/README.md`, `deploy/render/README.md`) | Documenté, à ratifier | Ayoub |

## 7. Portes de validation avant RCS-92 live

1. Le schéma réel (préproduction + local) et la cible hybride sont documentés, comparés et approuvés (incluant l'arbitrage sur l'écart HTTP standard-library vs FastAPI de la PR #56).
2. Les droits, licences, régions, transferts et rétentions sont vérifiés pour chaque modèle et jeu de données.
3. Les secrets, interfaces réseau et journaux sont contrôlés ; les tests négatifs pertinents passent.
4. Le matériel et le runtime local sont relevés (§2.2 : Ollama `0.40.22` et écoute loopback vérifiés, deux modèles A/B pré-téléchargés avec digests consignés, Python 3.12.16 / `requests 2.34.2` validés en dry-run `NO_GO_TECHNIQUE`). Restent à relever au moment de la campagne : démarrage/limites Docker si conteneurisé, revalidation des digests et configuration effective ; aucun appel live avant levée des portes §7.
5. Les trois scénarios de dimensionnement et de coût sont documentés (§3.2) ; le budget éventuel est explicitement autorisé (**0 €** pour Parcours A). Aucun cloud payant ne doit être créé avant cette autorisation.
6. L'équipe autorise explicitement une recette locale, synthétique et non clinique.
7. Le commit et la configuration (`RCS92_*`, digests A/B, seuils SLO §5.2) de la recette sont épinglés pour permettre la preuve `RCS-92`, puis `RCS-93` et `RCS-94`.
8. Pour toute cible cloud future, le fournisseur et la région sont ratifiés collectivement ; crédits gratuits et conditions de sortie ne sont pas supposés acquis.

En cas d'absence d'une de ces validations, rester sur le parcours C et ne pas exécuter `--allow-live`.

## 8. Liens avec les autres tickets TP08

- **RCS-92** : service local (`127.0.0.1:8080`) et preuve d'une inférence réelle (`evidence/smoke.json`), uniquement après levée des portes §7.
- **RCS-93** : charge (`scripts/tp08_load_test.py`), avec deux paliers (c=1/N=12 et c=3/N=18) sur l'environnement autorisé et seuils §5.2 ratifiés avant mesure.
- **RCS-94** : panne contrôlée backend Ollama (`docs/incident_runbook.md`), readiness `503`, reprise sous RTO ratifié et nouvelle inférence valide.
- **RCS-95** : consolidation des preuves, coûts (`RCS-90`), sécurité et décision GO/NO-GO.
- **RCS-43 / RCS-66 / RCS-89** : architecture applicative/multimodale, exigences de sécurité/RGPD, minimisation des traces et monitoring.

Une CI verte, un mock, un test HTTP ou une recette de l'application métier ne démontrent pas à eux seuls une inférence réelle, une capacité de charge ou une reprise du backend.

## 9. Décision collective — à compléter

| Rôle | Décision / réserves | Nom | Date | Référence de validation |
|---|---|---|---|---|
| Exploitation / topologie | **AVIS FAVORABLE SOUS CONDITIONS** — Accord sur le Parcours A local (`127.0.0.1`) à **0 €** avec repli immédiat en Parcours C dès qu'une porte §7 manque ; maintien intact de **Render + Neon** comme solution de secours ; réutilisation exclusive du groupe Azure `rg-robocare-sentinel` en `France Central` sans création d'une seconde infrastructure ni dépense nouvelle, avec workflow CI/CD Azure strictement opt-in (`RCS_AZURE_DEPLOY_ENABLED`) et OIDC sans secret statique. Aucun accord pour le Parcours B (GPU distant), une dépense cloud nouvelle ou un usage clinique. | Ayoub Manie | 17/12/2026 | Validation conditionnelle — RCS-91 §9 |
| Architecture / coûts | **AVIS FAVORABLE SOUS CONDITIONS** — Azure principal pour la démonstration, Render + Neon en secours ; Parcours A local CPU, loopback et données synthétiques, repli C si une porte manque. Réutilisation exclusive de `rg-robocare-sentinel` (France Central), aucune infrastructure ni dépense nouvelle. Crédit Azure communiqué : 90 € sur 91 €, à confirmer par relevé ; coûts cloud managés ND. CI/CD Azure conditionné à OIDC/RBAC et contrôle budgétaire. Authentification API Azure 9/9, persistance PostgreSQL après redémarrage, reprise 18 522 ms ; Lia CPU FR/EN fonctionnelle, qualité non évaluée. Seuil Ollama proposé ≤ 60 s à confirmer collectivement. Parcours B/GPU et usage clinique non autorisés. | Gémima Ondele Pourou (accord confirmé dans le chat) | 17/12/2026 | Texte consolidé accepté par Gémima dans le chat du 17/12 ; transcription par assistant, sans prétendre à une signature manuscrite. |
| Sécurité / métier | **AVIS FAVORABLE SOUS CONDITIONS** — Accord sur le Parcours A pour une recette pédagogique locale utilisant exclusivement des données synthétiques. Maintien obligatoire du HITL, absence de données patients réelles, absence de commande automatique sur les équipements médicaux et restriction du service à `127.0.0.1`. Avant tout test live : vérification des licences et empreintes SHA-256 des modèles A/B, contrôle de l'isolation réseau, validation des SLO et confirmation de la procédure de repli. À défaut, maintien du Parcours C (NO-GO). Aucun accord pour une dépense cloud, un traitement de données réelles ou un déploiement en production. | Aminata | 17/12/2026 | Validation conditionnelle — RCS-91 §9 |
| Données / stockage | **AVIS FAVORABLE SOUS CONDITIONS** — Azure (`rg-robocare-sentinel`, France Central) est l'environnement principal de démonstration, sur sa branche Neon dédiée `rcs-azure-demo` avec le rôle restreint `rcs_runtime`. Render + Neon PostgreSQL 16 main (`eu-central-1`, PITR 6 h) restent intacts en secours. Le local (Parcours A, `127.0.0.1`, 0 €) est réservé au développement et aux essais scientifiques, avec repli C. Conditions : (1) données exclusivement synthétiques ou publiques autorisées (fixture T01, AI4I), aucune donnée patient ; (2) sorties RCS-92/93/94 minimisées (ni prompt, ni réponse, ni `trace_id` individuel), hors Git tant que la campagne n'est pas ratifiée ; (3) secrets uniquement dans les gestionnaires Azure et Render, jamais dans Git ni dans les journaux ; (4) aucune migration vers PostgreSQL Azure avant la soutenance ; toute migration Neon suit `docs/100` (instantané, restauration isolée, rollback) et passe par l'accord du responsable données avant exécution ; (5) aucune copie de Neon main vers Azure, ni nouvelle base ou stockage objet facturable sans décision ; (6) journaux techniques minimisés, sans donnée sensible, et rétention bornée avant activation d'une destination de logs Azure ; (7) SQLite V1 reste la référence de recette, PostgreSQL 16 le moteur de préproduction, et le schéma V2 (#66) un POC non adopté. Aucun accord pour des données réelles, un stockage public ou une dépense nouvelle. | Omar | 17/12/2026 | RCS-91, commentaire Jira #11035 du 17/12 (Omar) |
| Service / preuve d'inférence | **AVIS FAVORABLE SOUS CONDITIONS** — Pour le Parcours A local CPU uniquement, je recommande `Qwen/Qwen2.5-0.5B-Instruct` comme modèle A principal (rév. `eaa56b503cc0a8a4d15de1dd8bd2a7e95a716be2`, SHA-256 poids `fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe`, Apache-2.0) et `HuggingFaceTB/SmolLM2-135M-Instruct` comme modèle B comparateur léger (rév. `12fd25f77366fa6b3b4b768ec3050bf629380bac`, SHA-256 poids `5af571cbf074e6d21a03528d2330792e532ca608f24ac70a143f6b369968ab8c`, Apache-2.0). Le smoke CPU HTTP isolé CI `50036240117` a donné une génération chacune : Qwen `6 278,6 ms`, `exact_match_fixture=true` ; SmolLM2 `3 992,117 ms`, `exact_match_fixture=false`. Ces résultats orientent le choix mais ne constituent ni benchmark gelé, ni mesure comparative statistique, ni validation clinique. Azure héberge le runtime applicatif en France Central mais aucun LLM actif n'est attesté : l'assistant CPU Azure est documenté désactivé, aucun GPU n'est alloué. LFM2-350M présent dans `hosted_assistant.py` est un autre chemin applicatif, pas une preuve d'inférence Azure. Avis favorable pour préparer les essais contrôlés synthétiques locaux après vérification de toutes les portes §7 ; RCS-93/RCS-94 seulement après ratification de leurs seuils/protocoles et procédure de repli. Aucun test live Azure, GPU, appel payant, donnée patient ou usage clinique autorisé. Si une porte manque : Parcours C. | Elias | 17/12/2026 | RCS-91 §9 ; preuve CI `evidence/rcs92/50036240117/smoke.json` ; avis détaillé [PR #94](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/94) |

**Statut courant : 5/5 avis favorables sous conditions (Aminata, Ayoub, Gémima, Omar, Elias) — Parcours A local retenu sous conditions ; pas de GO Azure live ni production clinique.** La décision collective lève le seul prérequis de signature de §9. Elle ne vaut pas exécution automatique : les digests Ollama locaux A/B sont pré-épinglés (§6, 18/12/2026) mais aucune inférence live (`--allow-live`) n'est lancée tant que la PR #56 reste en Draft, que les portes techniques §7 restantes ne sont pas levées et que les seuils SLO §5.2 (`RCS-93`/`RCS-94`) ne sont pas ratifiés ; toute dépense reste interdite.

## 10. Précisions données / stockage et preuves RCS-93

- **SQLite V1** (`sql/001_init_schema.sql`) reste la référence canonique de recette locale. La préproduction documentée utilise **Neon PostgreSQL 16** et ses propres migrations applicatives ; elle n'utilise pas nécessairement le schéma expérimental #66. La cible logique **PostgreSQL/JSONB et stockage objet** est cohérente avec le cadrage du 24/11 ; le choix de fournisseur et l'adoption/migration du schéma V2 restent des décisions distinctes à ratifier.
- Les sorties de charge `RCS-93` (`outputs/rcs93_load_*`, CSV par requête et résumé JSON) sont des artefacts de mesure minimisés : identifiant de fixture synthétique, stratégie, statuts HTTP, latences et métadonnées machine. Elles ne doivent contenir ni prompt, ni réponse, ni `trace_id` individuel.
- Ces sorties ne sont pas versionnées dans Git tant que la campagne, les seuils et les conditions d'exécution n'ont pas été ratifiés. Les résultats restent **ND** tant qu'aucune campagne autorisée n'a été exécutée.

## 11. Actualisation de la topologie constatée et arbitrage proposé — 12/12/2026

Contrôle en lecture seule de Render et du projet Neon associé à RoboCare ; aucun accès aux secrets ni aux données de la base, aucune modification de configuration.

| Composant | Configuration constatée | Limite de la preuve |
|---|---|---|
| Render | Web service Python, plan de service Free, Frankfurt, 1 instance, branche `dev/governance-integration`, auto-déploiement désactivé | Le domaine HTTPS est public au niveau réseau ; ne pas le présenter comme réseau cloud privé |
| Version Render | `9446d8a4f0ace10286d1cdd4f1ace89345aba7eb` ; dernier déploiement LIVE terminé le 10/12/2026 à 12:25:27 CET | Ne couvre pas les nouvelles PR UX ; recette distante du nouveau HEAD non exécutée |
| Entrée et démarrage | `/healthz` ; `scripts/run_rcs_render_preview.py` | La configuration ne prouve pas l'absence de vulnérabilité ou la réussite de tous les parcours |
| Projet Neon RoboCare | PostgreSQL 16, AWS `eu-central-1`, fenêtre de restauration configurée de `21 600 s` (6 h) | Métadonnées de projet uniquement : aucune nouvelle recette de connexion/restauration, aucun contrôle du contenu ou du coût |
| Modèle local TP08 | Service logiciel canonique #56 (HEAD `bbcb7c2784b710d71b40d080215ea475936afc06`, commit documentaire du 15/12/2026), Ollama `0.40.22` loopback (`127.0.0.1:11434`) et fixtures synthétiques | CI du nouveau HEAD à confirmer ; Ollama `0.40.22` installé et vérifié à vide (`0` modèle téléchargé, §2.2) ; aucun moteur live lancé |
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
    S["Client smoke / fixture autorisée"] -->|loopback 127.0.0.1:8080| A["API RCS-92"]
    A -->|loopback 127.0.0.1:11434| O["Ollama local, A/B épinglés"]
    A --> E["Preuves locales minimisées hors Git avant validation"]
  end
```

Le lien Render -> Neon représente le périmètre de préproduction documenté dans les recettes antérieures ; la lecture actuelle des métadonnées des deux services ne constitue pas un nouveau test de connexion. Il n'existe pas dans cette décision de liaison publique autorisée entre Render et Ollama local.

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
- Préférer le parcours A local CPU/Apple Silicon pour la preuve pédagogique, si les modèles et la machine sont autorisés et les critères de sécurité et coût satisfaits (Ollama `0.40.22` déjà installé et vérifié à vide sur l'hôte candidat). Le service #56 est actuellement HTTP standard-library, pas FastAPI : cette divergence du parcours A décrit dans le sujet doit être acceptée explicitement ou corrigée avant de revendiquer une conformité stricte au TP08. Le réseau Docker et le placement de l'API sur l'hôte restent à vérifier après démarrage de Docker Desktop.
- Pour A, la région d'un fournisseur distant est sans objet si le chemin d'exécution est intégralement local ; la localisation de la machine (France), des données, des artefacts et les éventuels téléchargements restent documentés. L'arbitrage Azure/AWS/GCP relève de la cible future et non d'une obligation de créer un service cloud pour prouver A. Cette distinction clarifie les portes §7, sous réserve d'accord collectif.
- B reste non autorisé (GPU distant et dépenses) ; C reste le repli en l'absence d'une seule porte applicable. Aucun compte de crédit Azure, coût de GPU, seuil SLO ratifié ou droit de transfert n'est présumé acquis.
- Après accord : télécharger les modèles A/B validés sous Ollama `0.40.22`, épingler SHA de l'API, versions/digests des modèles, preuves de droits et matériel, exécuter d'abord le contrat et les tests négatifs autorisés, puis seulement le smoke `RCS-92`, les deux paliers `RCS-93` et la reprise `RCS-94`. `RCS-95` consolide les mesures réelles et leurs limites.

Cette proposition de coordination ne remplace aucune signature du tableau §9. `RCS-91` demeure **BROUILLON — NON RATIFIÉ** ; aucune exécution live ni nouvelle dépense autorisée par cet ajout.

### 11.3. Faits mesurés et convergence constatée — 17/12/2026

Ce relevé complète l'instantané historique du 12/12/2026 (§11) sans le réécrire et sans lever l'état **BROUILLON — NON RATIFIÉ** tant que §9 ne compte pas 5/5 accords.

| Volet | Fait mesuré / constaté au 17/12/2026 | Qualification et limite de la preuve |
|---|---|---|
| Miroir académique Azure (`rg-robocare-sentinel`, `France Central`) | Test opérateur de reprise et persistance PostgreSQL rapporté dans `RCS-91` (`docs/99_rcs68_dossier_cloture_2026-12-15.md` §9) : préférence `37` retrouvée après redémarrage puis restaurée à `80` ; retour de l'API authentifiée mesuré à **`18 522 ms`** (`18,522 s`). Conteneurisation et workflow CI/CD opt-in (`.github/workflows/rcs-azure-deploy.yml`, OIDC sans secret statique, `RCS_AZURE_DEPLOY_ENABLED` désactivé) vérifiés dans PR #53 (`ac98776`) | `mesuré` sur version hébergée antérieure ; ne prouve ni une charge soutenue, ni un SLA clinique, ni l'activation du déploiement OIDC ; **Render + Neon** restent intacts en secours (`a06b96f` au contrôle du 17/12) |
| Inférence CPU isolée CI (`RCS-92`, run `50036240117`) | Exécution loopback CI (`evidence/rcs92/50036240117/smoke.json`, runner Ubuntu 24.04 CPU, service `c2a93e5`, `paid_api_calls=0`, `prompt_stored=false`, `answer_stored=false`, 4 sondes négatives `403`, `/healthz=200`, `/readyz=200`, `/v1/generate=200`) : `HuggingFaceTB/SmolLM2-135M-Instruct` (**`Apache-2.0`**, rév. `12fd25f7`, `3 992,117 ms`, `exact_match_fixture=false`) et `Qwen/Qwen2.5-0.5B-Instruct` (**`Apache-2.0`**, rév. `eaa56b50`, `6 278,600 ms`, `exact_match_fixture=true`) | `mesuré` (`loopback_ci_only`, 1 génération par modèle) ; `frozen_workload_evaluated=false`, `clinical_validation=false` ; ne remplace ni le benchmark gelé ni une campagne locale autorisée sur hôte Parcours A |
| Convergence branches / PR | **PR #74** (`RCS-93/94`) fusionnée dans **`#56`** (`dev/genai-diffusion-llm`) après approbation d'Ayoub sur `ed5785e` ; **PR #82** (dossier préparatoire `RCS-68/95` + preuves) fusionnée dans **`dev/platform-monitoring`** (`3666773`) ; **PR #18** (`420510f`, MCD/MLD JMerise V1) intégrée dans `main` puis resynchronisée par merge non forcé dans `dev/platform-monitoring` ; **PR #53** (`ac98776`) à **63/63 checks verts** (incluant `RCS-91 Azure container build and configuration` et `RCS-91 — Render private preview boundary`) | `mesuré` (Git / GitHub Actions) ; une CI verte ou une fusion préparatoire ne remplace pas la ratification collective 5/5 de `RCS-91` ni les recettes métier |

## 12. Arbitrage préparé pour la clôture du 15/12/2026 et compléments des 16–17/12/2026

- **15/12/2026** : Réponse à la réserve de stockage d'Omar : trois périmètres explicitement séparés (§4 et §10). La préférence proposée est A local CPU si toutes les portes applicables sont levées, sinon C ; conserver Render/Neon pour la démonstration métier historique, sans coût nouveau. B/GPU distant et production clinique restent NO-GO. La recette Windows communiquée par Gémima a montré une génération applicative locale SmolLM2, route A, `3172 ms`, avec réponse incohérente : ce n'est pas le smoke canonique `RCS-92`, ni une validation qualité ou charge. Le contrôle CI du 15/12 sur PR #73 avant modification était 24/24.
- **16/12/2026 (préparation ratification collective sur `dev/platform-monitoring`)** :
  - Alignement technique complet sur le contrat PR #56 (`bbcb7c2`, ports `127.0.0.1:8080` et `127.0.0.1:11434`, 13 variables `RCS92_*` + `RCS92_SERVICE_URL`, `/healthz`, `/readyz`, `/v1/generate`) et sur `deploy/render/README.md` (PR #53).
  - Intégration du relevé matériel et runtime réel de l'hôte candidat Ayoub Manie (MacBook Pro Apple M2 Pro, 12 cœurs CPU / 19 cœurs GPU, 16 Go RAM unifiée, macOS 27.2.1, Python 3.12.16 + `.venv` `requests 2.34.2`, Ollama `0.40.22` installé et vérifié `200 OK` sur `127.0.0.1:11434/api/tags` puis arrêté, 0 modèle téléchargé, Docker 29.8.2 démon arrêté ; 22/22 tests unitaires PR #56 et test à blanc `NO_GO_TECHNIQUE` réussis sans inférence live).
  - Formalisation de l'architecture hybride cible (voie critique locale/edge sans blocage LLM + préprod Render/Neon + cible cloud découplée), du comparatif multi-axes Azure (prioritaire) vs AWS vs GCP, des 3 scénarios S1/S2/S3 qualifiés rigoureusement, de la checklist de sécurité vérifiable et des SLO candidats (dont RTO `RCS-94`).
  - Aucun accord individuel n'est déduit des commentaires techniques. Les cinq décisions du §9 restent à signer par leurs auteurs ; aucun changement de statut, autorisation live ou choix fournisseur par ce document.
- **17/12/2026 (signatures partielles §9 et convergence J-1 sur `dev/platform-monitoring`)** :
  - **Signatures §9 : 2/5 collectées** — **Aminata** (`Sécurité / métier`, `ab1f7bf`) et **Ayoub Manie** (`Exploitation / topologie`, `17/12/2026`), toutes deux en **`AVIS FAVORABLE SOUS CONDITIONS`** (Parcours A local `127.0.0.1` à 0 € avec repli C, maintien intact de Render + Neon en secours, réutilisation exclusive du groupe Azure `rg-robocare-sentinel` en `France Central` sans seconde infrastructure ni dépense nouvelle).
  - Intégration des faits mesurés du 17/12 (§6 et §11.3) : reprise Azure Container Apps mesurée à **`18 522 ms`** avec persistance PostgreSQL vérifiée (préférence `37` retrouvée après redémarrage puis restaurée à `80`), CI CPU isolée **`50036240117`** sur `SmolLM2-135M-Instruct` (`3 992,117 ms`) et `Qwen2.5-0.5B-Instruct` (`6 278,600 ms`) sous licence **`Apache-2.0`**, fusion de **`#74` dans `#56`** et de **`#82` dans `dev/platform-monitoring`**, et resynchronisation non forcée de `main` (`#18` / `420510f`).
  - **Maintien explicite du statut `BROUILLON — NON RATIFIÉ`** tant que **Gémima** (`Architecture / coûts`), **Omar** (`Données / stockage`) et **Elias** (`Service / preuve d'inférence`) n'ont pas complété et signé leurs trois lignes en §9. Aucune exécution live locale non ratifiée, aucun déploiement CI/CD Azure activé, aucune dépense nouvelle et aucun changement de statut Jira n'est autorisé par cette mise à jour.


### Mise à jour du 17/12 — après fusion de #53

Le §9 est la référence courante pour les accords, les relevés précédents restent historiques. #53 est fusionnée dans main à aa04851 ; Render sert ac98776 (déploiement dep-dci0kuon74is73b9d00g). L'accueil Render sans clé a été vérifié. Azure affiche encore le formulaire historique ; déploiement opt-in ignoré. La preuve Azure de reprise applicative/BDD à 18 522 ms (≤ 60 s) est distincte de l'essai Ollama encore ND. Voir [runbook RCS-94](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/blob/c69999aad2e813db26ce2525974c0b055c369f51/docs/incident_runbook.md). Ayoub prévoit le test après 5/5 et sortie de brouillon de #56. Cet arbitrage n'autorise aucune dépense ni inférence non ratifiée.


### 11.4. Signature Elias et choix des modèles — 17/12/2026

- **§9 complété à 5/5 :** Elias donne un avis favorable sous conditions au Parcours A local CPU, avec Qwen2.5-0.5B-Instruct comme modèle A et SmolLM2-135M-Instruct comme modèle B de comparaison. Les deux modèles sont Apache-2.0 et les révisions/empreintes sont consignées en §6 et dans `evidence/rcs92/50036240117/smoke.json`.
- **Lecture de la preuve :** une seule génération CPU HTTP isolée par modèle en CI ; Qwen a réussi l'exact match de la fixture, SmolLM2 non. Les latences observées ne sont pas un benchmark comparatif, car il n'y a qu'un essai par modèle et aucun workload TP04 gelé.
- **Azure :** l'application est déployée en France Central, mais aucun modèle IA n'est attesté actif sur Azure. L'assistant CPU y est documenté désactivé ; pas de GPU et pas d'endpoint Azure OpenAI/AI Foundry prouvé. LFM2-350M référencé dans `src/rcs/hosted_assistant.py` est un candidat d'un autre chemin d'assistant, pas une preuve d'exécution Azure.
- **Autorisation :** la signature §9 permet de préparer la recette pédagogique synthétique locale. Avant tout `--allow-live`, il reste à vérifier sur l'hôte candidat les versions/digests réels des deux modèles Ollama, les droits et variables `RIGHTS_VERIFIED`, l'isolation réseau, l'absence de données personnelles et le commit/configuration épinglés. Les SLO et protocoles RCS-93/RCS-94 doivent être ratifiés avant les essais de charge et de reprise. Aucun essai live Azure, GPU, endpoint payant, dépense nouvelle ou usage clinique n'est autorisé.
- **Repli :** si une porte §7 n'est pas satisfaite, rester sur le Parcours C et ne pas exécuter l'inférence live.


## Archive de coordination issue de main — relevé antérieur du 17/12

Ce relevé est historique ; les décisions et preuves plus récentes du présent document prévalent.

### Relevé historique de coordination

Ce relevé décrit un état antérieur. La refonte Omar #86 est fusionnée dans `dev/governance-integration` (b2ef92a), #85 fermée sans fusion sur décision de coordination, React différé. Le candidat applicatif `a06b96f18c8dd14d33ecc0a2430e0c2bd089e83d` est en préproduction Render (déploiement `dep-dchj3tqvcj2c73c5rg1g`, healthz alive). Le commit documentaire `8c24b47282eba407702076e2a888687960bb7a7e` avait 61/61 check-runs réussis. Les migrations v8.1/v9/v10 ont été exécutées sur Neon avec instantané et restauration isolée contrôlés (16 tables, 79 colonnes, 24 lignes historiques), voir [procédure et preuve](100_rcs_migrations_v9_v10_procedure.md). Ce n'est pas une adoption du POC V2 ni une preuve de recette humaine distante de neuf profils. Lia : CI synthétique, actifs locaux et moteur réel à vérifier sur Render.

#82 est fusionnée dans dev/platform-monitoring (`3666773701df5e5d0dcf788f1f65fa2bdd4fe26b`) après revue documentaire de coordination; aucune ratification implicite. RCS-23/26/27 terminés par coordination sur leur périmètre documentaire/faisabilité, 49/95 Jira terminés à ce relevé. OneDrive consolidé le 17/12 et mis à jour en ligne par Gémima (confirmation de la coordinatrice). Aminata doit compléter les documents existants, sans inventer de preuves ni dupliquer le dossier.

**Décision de pilotage :** Azure cible à réaliser pour les modèles et capacités, Render+Neon repli stable. Azure for Students annoncé par Ayoub ; aucun solde, quota, coût ni instance miroir réellement vérifiés ici. La cible ne vaut pas accord pour dépense, exposition publique d'Ollama, inférence live ni production clinique. Conserver les portes RCS-91 à 95 ; autorisation et preuves distinctes. #53 reste soumise à la protection de main et à l'approbation indépendante du HEAD intégré. Le dossier de clôture est préparatoire, pas un GO de production.

## Annexe de traçabilité — version de coordination antérieure (06/12, historique)

Les sections suivantes sont conservées pour provenance ; elles ne définissent plus l'état actuel ni la topologie ratifiée.

# RoboCare Sentinel — Décision de déploiement TP08 (RCS-91 / RCS-95)

**État du 05/12/2026 : parcours C constaté pour les tests actuels ; NO-GO technique pour l'inférence. Parcours A recommandé sous conditions, non activé.** Version de travail de coordination pour revue d'Ayoub, Omar, Aminata et Elias. Aucun budget ni accès à des données réelles n'est engagé.

## 1. Comparatif des architectures

| Critère | A — CPU local | B — GPU distant | C — sans moteur |
|---|---|---|---|
| Topologie | Compose, moteur Ollama, API sur loopback ; réseau privé | VM NVIDIA autorisée, vLLM, tunnel SSH, pas de port IA public | API désactivée, tests logiciels, preuve de blocage |
| Données | Uniquement fixture documentaire synthétique autorisée ; prompts locaux | Transfert à interdire avant droits, région, rétention, budget, sécurité validés | Aucune génération ni transfert |
| Coût | Électricité / matériel / temps à documenter, non gratuit par hypothèse | GPU-heure, stockage, réseau, exploitation, arrêt et facture | Aucun coût d'inférence mesuré ; temps/CI restent à distinguer |
| Risques | RAM/latence, modèle non téléchargé, isolement, disponibilité | Coûts, exposition, transfert, disponibilité et licences | Impossible de démontrer l'inférence ou la qualité métier |
| Décision | Candidat prioritaire | Option non autorisée à ce stade | État technique constaté, NO-GO inférence |

## 2. Topologie observée et cible

```mermaid
flowchart LR
  subgraph Actual["AS BUILT — PR #55, tests"]
    S["Smoke local, fixture fixe"] --> H["API loopback HTTP standard-library"]
    H --> Z["health 200"]
    H --> R["readiness 503 / inférence désactivée"]
    R --> N["NO-GO technique"]
  end
  subgraph Candidate["TO BE — parcours A à valider"]
    U["Poste de démonstration"] --> A["API 127.0.0.1"]
    A --> P["Politique source / modèle / budget"]
    P --> O["Moteur Ollama isolé"]
    P --> T["Traces minimisées"]
  end
```

Le service #55 est actuellement Python standard-library, pas FastAPI ni Docker Compose déployé. L'adaptateur attend une origine loopback exacte : le réseau Compose privé nécessite une adaptation explicite et testée du transport (ou moteur local sur l'hôte avec port publié uniquement sur loopback), pas une désactivation du garde-fou. Ne pas configurer un nom distant ou exposer 11434/8000 à Internet. Le MVP #53 sur 8765 est un autre processus : il ne prouve pas l'inférence TP08.

## 3. Préconditions d'activation A

- Choisir une machine autorisée et consigner CPU/RAM, système, moteur/version, modèle exact/tag et empreinte vérifiée, licence des poids et conditions de redistribution, source synthétique et droit d'utilisation. Aucun modèle n'est imposé par ce document.
- Architecture et frontière validées par Ayoub ; sécurité/usage par Aminata ; version du modèle et configuration par Elias ; capacité/coût par Omar. Les drapeaux `TP08_ENABLE_INFERENCE=1` et `TP08_DATA_AUTHORIZED=1` ne sont activés qu'après validation requise.
- API loopback, aucune entrée libre dans l'incrément initial, 64 tokens maximum, absence de proxy/redirection, aucune conservation de prompts ou réponses dans la preuve. Pas de secret dans Git ; variables locales ; logs minimisés ; arrêt du service en fin d'essai.
- Mises à jour et rollback : versions épinglées, documenter SHA et modèle, conserver POC SQLite V1, tester rétablissement uniquement sur propre service ; si readiness échoue, attente/refus et aucune preuve PASS.
- Le passage à Compose/FastAPI est une intégration à réaliser selon topologie réelle, non une capacité présente. Aucun SLA de production ni accès hospitalier.

## 4. Preuve actuelle : parcours C

PR #55, code testé sur `409baf9dc6043c4f3cd547457816fd6d2d082021` : [run 47529764416](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47529764416), 12 tests réussis, dont HTTP réel sur loopback, health 200, readiness 503, inférence non tentée et décision NO_GO_TECHNIQUE. Le smoke est généré dans un dossier temporaire du test, pas une preuve de modèle disponible. Tests de sécurité du contrat : URL exacte, no proxy/redirect, Host/Origin, refus de saisie libre. Aucun résultat de qualité métier ou mesure de coût/énergie.

## 5. Critères d'acceptation et séquence TP08

RCS-91 : document et comparaison prêts ; choix et frontière à relire/ratifier. RCS-92 : seulement après accord, exécuter health/readiness et réelle inférence, exporter evidence/smoke.json sans prompt/réponse, SHA et contexte matériel. RCS-93 : charge sur la même fixture et le même modèle, concurrence 1 puis 3 à ajuster avant essai, 64 tokens, 12 puis 18 requêtes proposées (démarrer à 4 si CPU faible), N, erreurs, moyenne, p95 indicatif et débit ; succès HTTP distinct du succès métier. RCS-94 : arrêter le propre backend, démontrer 503 puis reprise avec trace d'une nouvelle inférence, durée et risques. RCS-95 : matrice fonctionnel, sécurité, capacité, fiabilité, économie ; NO-GO sans inférence ou sécurité non maîtrisée, aucun GO clinique. SLO à fixer avant mesure.

## 6. Économie et décision

Comparaison pédagogique 150 EUR API / 120 EUR GPU = 30 EUR d'écart arithmétique, non une facture ni une comparaison validée. Coût par succès métier = coût alloué au même workload / succès métier validés, ND si coût incomplet ou zéro succès. Énergie et CO2e ND sans mesure/estimation sourcée. Réutiliser les registres RCS-90. Voir docs/50_rcs95_tp08_decision_preparation.md et docs/59_rcs43_architecture_as_built_target.md. Le choix de préparation C n'autorise aucune dépense, ni inférence réelle, ni transfert de données.

## Hébergement multimodal cible

Voir docs/60_rcs43_multimodal_storage_hosting.md : Pages public statique + MVP local privé en premier ; front Vercel éventuellement, API et PostgreSQL/objet privés en cloud seulement après benchmark, droits, sécurité, budget et approbation. Pas de publication de données réelles ni connexion automatique à localhost. Candidats non déployés.


## Actualisation des preuves et décision de coordination — 05/12/2026

Le [prototype public](https://gemimaondele.github.io/Generative-ai-and-diffusion-models-project/platform/) est vérifié sur HTTPS ([run 47569701443](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47569701443)). Le [MVP local #53](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/53) possède une recette exécutée sur c9c0355 (28/28 workflows ; [run 47569271760](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47569271760)). Démarrage : `python scripts/run_rcs_mvp.py --download-ai4i`, puis http://127.0.0.1:8765. Le serveur local n'est pas à publier sur Internet.

Le dossier RCS-95, section 7 de docs/50_rcs95_tp08_decision_preparation.md, consolide les preuves actuelles. La préparation de coordination est achevée pour le parcours C ; le GO d'inférence reste refusé faute de preuve et validation collective RCS-91. Les trois scénarios financiers de sensibilité RCS-90 sont des hypothèses non ratifiées, isolées des registres réels. Aucun changement de responsabilité ni ratification implicite.


## 06/12/2026 — Préproduction privée du MVP, distincte de l'inférence

Une proposition de frontière de test a été implémentée dans `deploy/private-preview/` et `src/rcs/preview_gateway.py`. Elle ne change pas la décision TP08 : parcours C, NO-GO inférence. Prototype GitHub Pages v7 publié, MVP local fonctionnel ; URL distante non provisionnée. Le serveur WSGI continue d'écouter sur 127.0.0.1:8765. Le reverse proxy TLS envisagé, sur le même hôte, doit écraser le secret d'edge et contrôler un réseau de test étroit ; aucune exposition du port backend. Comptes de test privés distincts et générés hors Git, aucun jeton d'amorçage accepté, sessions révoquées, pas d'identité institutionnelle. L'environnement refuse le démarrage sans activation explicite après ratification.

Preuve [47610662018](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47610662018) : trois tests de frontière, échec attendu sans approbation, image Docker construite et démarrage de préparation hors réseau. Ce n'est pas une preuve de TLS public, de charge ou de déploiement. Le fichier Caddyfile n'a pas été appliqué à un hôte. Aucun fournisseur choisi, compte cloud connecté, coût engagé ou URL distante créée. Render proposé comme candidat à examiner ; ne pas réutiliser les ressources DSCC. RCS-91 : validation collective et choix de l'hébergeur, budget, DNS, réseau/VPN, TLS, rétention et plan de repli encore nécessaires avant activation. Voir [runbook](../deploy/private-preview/README.md).

