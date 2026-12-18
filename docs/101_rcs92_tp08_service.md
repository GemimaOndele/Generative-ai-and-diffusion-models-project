# RCS-92 — Service d'inférence TP08 (préparation technique)

**Pilote : Elias.** Cette contribution prépare une API d'inférence locale. Elle ne constitue pas une preuve d'inférence réelle ni une autorisation de transfert de données.

## Implémentation

- \`tools/rcs92_inference_service.py\` : serveur HTTP standard-library, loopback uniquement.
- \`GET /healthz\` : disponibilité du processus HTTP uniquement.
- \`GET /readyz\` : vérifie que l'activation est explicite et que les deux modèles exacts sont présents dans le catalogue Ollama local avec les digests attendus.
- \`POST /v1/generate\` : le client transmet uniquement un \`case_id\` versionné et une stratégie facultative. Les champs \`task\`, \`input\`, \`context\`, \`category\` ou tout contenu libre sont rejetés ; le service reconstruit le cas depuis \`experiments/tp04_cases.jsonl\`.
- Les fixtures sensibles/hors périmètre (dont T10) sont refusées avant le chargement du runtime.
- Adaptateur \`OllamaLocalClient\` sur \`/api/generate\`, sans clé API et sans suivi des redirections HTTP. Toute URL non loopback est rejetée.
- Le runtime utilise la politique \`allow_paid_calls=False\` ; il ne charge aucun client fournisseur distant.
- \`Host\` est comparé exactement au loopback et au port d'écoute. Si \`Origin\` est présent, son schéma, hôte et port doivent correspondre exactement. Les clients CLI sans \`Origin\` sont autorisés explicitement ; l'adresse IP cliente doit rester loopback.
- Logs serveur : méthode et route normalisées sur des listes fermées, date uniquement ; méthodes et chemins inconnus remplacés par des constantes. Ni corps HTTP, ni chemin brut, ni query, ni prompt, ni réponse, ni secret.
- Tests HTTP avec orchestrateur factice : ils vérifient le contrat logiciel, pas une inférence réelle.

## Contrat HTTP

### \`GET /healthz\`

Réponse \`200\`, \`{"status":"ok","service":"rcs92"}\`. Cela prouve seulement que le processus HTTP répond.

### \`GET /readyz\`

- \`200\` uniquement si les deux modèles sont activés, les droits et la licence renseignés, le backend Ollama local répond à \`/api/tags\`, et les noms/digests correspondent exactement à la configuration.
- \`503\` avec \`inference_mode=NO_GO\` si la configuration, le backend ou l'identité des modèles manque.
- Les métadonnées publiques des modèles sont retournées ; aucune clé ni URL d'authentification.

### \`POST /v1/generate\`

Corps accepté :

\`\`\`json
{
  "case_id": "T01",
  "strategy": "v2"
}
\`\`\`

Seuls \`case_id\` et \`strategy\` sont acceptés. Les valeurs d'entrée sont lues depuis le fichier de fixtures versionné dans le dépôt. \`strategy\` accepte \`mono_a\`, \`mono_b\` ou \`v2\`. Les IDs inconnus sont refusés ; les fixtures \`sensitive\` et \`out_of_scope\` sont refusées avant tout appel.

Une génération non validée n'est jamais présentée comme un succès : HTTP \`409\` pour refus/abstention, \`502\` pour erreur d'inférence, \`503\` si le runtime local n'est pas prêt.

## Configuration Ollama locale

Après validation RCS-91, des droits et des modèles, renseigner dans l'environnement de la machine autorisée :

\`\`\`bash
export RCS92_LIVE_INFERENCE_ENABLED=1
export RCS92_DATA_AUTHORIZED=1
export RCS92_OLLAMA_URL=http://127.0.0.1:11434
export RCS92_MODEL_A='nom-a:tag'
export RCS92_MODEL_A_VERSION='version-a'
export RCS92_MODEL_A_DIGEST='sha256:<64 caractères hexadécimaux>'
export RCS92_MODEL_A_LICENSE='licence vérifiée'
export RCS92_MODEL_A_RIGHTS_VERIFIED=1
export RCS92_MODEL_B='nom-b:tag'
export RCS92_MODEL_B_VERSION='version-b'
export RCS92_MODEL_B_DIGEST='sha256:<64 caractères hexadécimaux>'
export RCS92_MODEL_B_LICENSE='licence vérifiée'
export RCS92_MODEL_B_RIGHTS_VERIFIED=1
\`\`\`

Le service exige deux modèles distincts, un digest exact pour chacun et un backend Ollama local. Il n'utilise ni \`TP04_ALLOW_PAID_CALLS\`, ni variable de clé fournisseur. Ne pas activer les variables avant validation collective de RCS-91 et des droits. Ne pas exposer le port sur une interface réseau publique.

### Observabilité TP09 (opt-in)

Par défaut, le runtime RCS-92 ne persiste aucune trace TP09 (`trace_sink` désactivé). Pour activer explicitement les événements JSONL minimisés, configurer `RCS92_TP09_TRACE_PATH` vers un fichier situé dans un répertoire privé hors du dépôt Git, par exemple un répertoire dédié sous le répertoire personnel de l'utilisateur de service. Le sink vérifie les permissions du répertoire/fichier et refuse les chemins dans le dépôt. Ne pas utiliser un dossier partagé ou synchronisé. Sans cette variable, aucune trace n'est écrite. Les événements ne contiennent ni prompt, ni réponse, ni hash de contenu.

```bash
export RCS92_TP09_TRACE_PATH="$HOME/.local/state/rcs92/tp09-events.jsonl"
```


## Tests logiciels

\`\`\`bash
python -m pip install -r requirements-rcs92.txt
python -m unittest discover -s tests -p "test_rcs92_inference_service.py" -v
python -m unittest discover -s tests -p "test_*.py" -v
\`\`\`

Les tests utilisent un orchestrateur factice et un serveur HTTP local de test. **Ils ne prouvent pas qu'un modèle Ollama a réellement généré une réponse** et ne doivent pas être utilisés comme \`evidence/smoke.json\`.

## Preuve réelle

\`evidence/smoke.json\` ne doit être produit qu'après une inférence réelle sur l'environnement autorisé. Pour un smoke RCS-92 individuel, conserver uniquement les métadonnées minimisées : date, commit, OS, Python, matériel, fournisseur local, modèle, version, digest, stratégie, latence, trace ID et statut. Cette conservation du `trace_id` concerne uniquement les smoke individuels autorisés (avant/après reprise RCS-94), jamais les exports de campagne RCS-93. Ne jamais copier prompt, réponse, clé, en-tête ou donnée sensible.

Sans validation RCS-91, backend Ollama opérationnel et génération réelle, le statut reste **NO-GO technique / preuve ND**. Un \`200\` sur \`/healthz\`, \`/readyz\` ou des tests unitaires ne satisfait pas le critère de génération TP08.

## Dépendances et coordination

- RCS-91 (Ayoub) : topologie, réseau, sécurité, autorisations et plan de repli.
- RCS-75/76 (Elias/Ayoub) : modèles A/B et orchestration.
- RCS-92 (Elias) : preuve d'inférence réelle.
- RCS-93 (Omar) : mesures de charge après preuve live.
- RCS-94 (Ayoub, contribution Elias) : comportement IA et reprise après panne.
- RCS-95 (Gémima) : consolidation et décision finale.

## État

Le contrat et ses tests sont renforcés sur \`dev/genai-diffusion-llm\`. La CI complète, la revue indépendante et l'inférence réelle restent à obtenir. Aucune dépense, aucun déploiement public, aucune preuve live et aucun GO ne sont revendiqués.


## Durcissement et smoke reproductible — 08/12/2026

Le service conserve une seule implémentation canonique : `tools/rcs92_inference_service.py`, branchée sur l'orchestrateur A/B/V2 et les fixtures synthétiques versionnées.

Contrôles supplémentaires :
- Le client HTTP Ollama ignore explicitement les variables de proxy de l'environnement (`ProxyHandler({})`) et refuse les redirections.
- La réponse backend est plafonnée à 1 Mo.
- L'adaptateur exige que le modèle renvoyé corresponde exactement au modèle configuré, que la génération soit terminée et que le nombre de tokens de sortie soit un entier compris entre 1 et 64.
- Les droits d'usage A et B doivent être attestés explicitement par `RCS92_MODEL_A_RIGHTS_VERIFIED=1` et `RCS92_MODEL_B_RIGHTS_VERIFIED=1` ; une simple chaîne de licence ne suffit pas.
- Les digests de manifeste A et B doivent être différents : deux tags Ollama distincts qui pointent vers les mêmes poids ne constituent pas deux modèles distincts.
- Les digests exacts A/B sont revérifiés après la génération. Si l'identité change pendant l'appel, le résultat n'est pas renvoyé et le service répond NO-GO.
- Le smoke ne transmet qu'un identifiant de fixture (`T01`) et une stratégie ; il n'accepte ni prompt libre ni contenu client. Le JSON ne conserve ni prompt ni réponse, uniquement les métadonnées et la preuve de résultat.

### Commandes

Contrat et tests sans modèle réel :

```bash
python -m pip install -r requirements-rcs92.txt
python -m unittest discover -s tests -p "test_rcs92_inference_service.py" -v
python -m compileall -q src tools tests scripts
python scripts/tp08_smoke.py --out outputs/smoke_readiness.json
```

Le dernier smoke sans `--allow-live` ne prouve que la disponibilité/readiness ; il ne doit pas être interprété comme une inférence. Il écrit par défaut dans `outputs/smoke_readiness.json`. Le chemin `evidence/smoke.json` est réservé au smoke live et tout smoke sans `--allow-live` qui tente de l’utiliser est refusé sans écriture.

Après validation collective RCS-91, des droits/licences, de la topologie et des modèles A/B sur la machine autorisée uniquement :

```bash
python scripts/tp08_smoke.py --allow-live --strategy mono_a --out evidence/smoke.json
```

Le smoke live doit retourner `decision=A_TESTER` et `inference.status=PASS`. Toute indisponibilité, différence de digest, génération incomplète ou métadonnée manquante conserve le NO-GO. Le test HTTP bout-en-bout avec orchestrateur simulé valide le contrat et la minimisation de preuve, mais ne remplace jamais cette exécution Ollama réelle.


### Temps de réponse et cycle de vie du runtime

L'orchestrateur est construit une seule fois au démarrage du processus HTTP ; il n'est plus reconstruit à chaque requête. La readiness utilise un cache court de 2 secondes pour les contrôles ordinaires, avec vérification forcée avant `/readyz` et après chaque génération. Le contrôle post-génération garantit que le digest A/B n'a pas changé pendant l'appel. Si la configuration live manque au démarrage, le service reste NO-GO jusqu'à son redémarrage après configuration autorisée.

Deux latences sont distinguées dans `evidence/smoke.json` :
- `latency_ms` : durée de génération rapportée par l'orchestrateur/service ;
- `http_elapsed_ms` : durée totale observée par le client smoke, incluant le trajet HTTP et les contrôles de readiness.

La seconde est la mesure pertinente pour la latence bout-en-bout ; RCS-93 doit conserver cette distinction.

## Contrôle complémentaire de minimisation HTTP — 12/12/2026

Les chemins inconnus et méthodes non prévues sont désormais journalisés uniquement avec des constantes. Les clés JSON dupliquées et les corps tronqués sont refusés avant l'appel à l'orchestrateur. Trois tests de régression couvrent les libellés de logs, les clés JSON dupliquées et les corps HTTP tronqués. Ces contrôles ne changent ni la topologie locale, ni la configuration d'autorisation, ni le périmètre synthétique ; aucun smoke réel ou déploiement n'est réalisé. La CI du nouveau HEAD et la revue indépendante actualisée restent nécessaires.
