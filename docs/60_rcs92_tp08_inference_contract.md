# RCS-92 — Contrat d'inférence locale TP08

**État : incrément préparatoire et testable ; aucune inférence réelle n'est revendiquée par ce commit.** Ce livrable prépare les endpoints et les contrôles du ticket. Il ne remplace pas la décision de topologie RCS-91, la validation des droits/modèle, ni une exécution réelle sur environnement autorisé.

## Périmètre

- Service HTTP Python standard-library, bind loopback uniquement (`127.0.0.1` par défaut).
- `GET /healthz` : disponibilité du processus.
- `GET /readyz` : configuration complète, autorisation explicite et présence du modèle exact sur Ollama local ; sinon HTTP 503.
- `POST /v1/generate` : appel unique à `POST /api/generate` du backend Ollama local ; réponse avec modèle, version déclarée, latence, `trace_id`, compteur d'appels et tokens si fournis.
- Refus par défaut si l'origine n'est pas une origine HTTP loopback exacte, si le modèle/version manquent, si `TP08_ENABLE_INFERENCE` ou `TP08_DATA_AUTHORIZED` ne valent pas `1`, ou si le cas/prompt diffère du seul scénario synthétique autorisé. `localhost` est normalisé en 127.0.0.1 ; proxys et redirections HTTP désactivés.
- Contrôles Host/Origin et type JSON, réponse limitée à 64 tokens via `num_predict`. L'allowlist fixe est volontaire : aucune saisie libre ni catégorie déclarée par le client ne suffit à autoriser une donnée. Une extension vers le workload J2 nécessite revue de son contrat et de ses droits.
- Les prompts, réponses et en-têtes ne sont jamais journalisés. Le script smoke n'enregistre ni prompt ni réponse.

## Configuration explicite

```bash
export TP08_MODEL='nom:tag-exact'
export TP08_MODEL_VERSION='checkpoint-ou-version-verifiee'
export TP08_MODEL_DIGEST='<empreinte SHA-256 du manifeste Ollama, ratifiée>'
export TP08_BACKEND_URL='http://127.0.0.1:11434'
export TP08_ENABLE_INFERENCE='1'
export TP08_DATA_AUTHORIZED='1'  # seulement après validation RCS-91 / droits
python -m src.tp08_service
```

Ne pas activer les deux derniers drapeaux tant que le modèle, sa licence, le matériel, les droits et la frontière de données n'ont pas été approuvés. Aucun secret API n'est nécessaire pour l'adaptateur Ollama local. Ne pas exposer le port sur le réseau.

## Recette reproductible

```bash
python -m unittest discover -s tests -p 'test_tp08_service.py' -v
python scripts/tp08_smoke.py --out evidence/smoke.json
# Après décision RCS-91, configuration locale autorisée et /readyz=200 :
python scripts/tp08_smoke.py --allow-live --out evidence/smoke.json
```

Sans `--allow-live`, le smoke ne fait aucune génération. Si le service est absent ou désactivé, le smoke conserve un résultat NO-GO (HTTP 0 si connexion impossible, ou readiness 503) sans inventer d'appel. Avec ce drapeau, il envoie uniquement un prompt synthétique fixe et enregistre les métadonnées de la réponse, sans prompt ni texte généré. La preuve ne devient PASS qu'après HTTP 200, réponse non vide, modèle et trace réels. Un modèle mocké dans les tests valide uniquement le contrat logiciel.

## Limites / critères encore ouverts

- RCS-91 est une dépendance bloquante : choix A/B/C, topologie, sécurité et budget doivent être décidés avant l'activation.
- Le modèle doit être réellement téléchargé (après autorisation) et sa version/checkpoint vérifiée ; le champ version est une déclaration de configuration, pas une attestation cryptographique.
- `evidence/smoke.json` doit être généré sur la machine autorisée après une inférence réelle. Le fichier du smoke ne prouve ni qualité métier ni validation clinique.
- RCS-93 (charge), RCS-94 (reprise) et RCS-95 (décision globale) restent séparés.
- Pas de données patients, pas de connexion à un équipement, pas de commande machine, pas d'exposition réseau ni de déploiement production.

## Fichiers

- `src/tp08_service.py` : service local et adaptateur Ollama.
- `scripts/tp08_smoke.py` : vérification health/readiness et preuve minimale sans contenu prompt/réponse.
- `tests/test_tp08_service.py` : contrôles d'autorisation, loopback, readiness, trace et refus.

## Revue et renforcement du 05/12/2026

Le [run 47529764416](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47529764416) au SHA `409baf9dc6043c4f3cd547457816fd6d2d082021` a validé le contrat logiciel, la compilation et un vrai test HTTP de l'API désactivée : health 200, readiness 503, inférence non tentée, NO-GO technique. Des tests vérifient également les origines trompeuses, les redirections/proxys désactivés, les catégories et contenus non autorisés, les catalogues mal formés, et le rejet de Host/Origin étrangers. Cela n'est pas une inférence réelle ni une validation de sécurité de production. RCS-91 et la preuve sur modèle autorisé restent requis.

## Contrôle d'identité du modèle — complément de coordination 06/12

L'activation exige désormais `TP08_MODEL_DIGEST` (64 caractères hexadécimaux, préfixe `sha256:` facultatif). La readiness vérifie un unique modèle nommé exactement comme prévu et le digest de manifeste déclaré par `/api/tags`. La génération vérifie ce catalogue avant et après l'appel, exige `done: true` et un nombre de tokens générés entier entre 1 et 64, et ne renvoie le digest que si ces contrôles passent. Le smoke conserve le digest, pas le texte de la réponse. Il enregistre également des métadonnées non identifiantes de reproductibilité (`os`, architecture, nombre de CPU logiques, RAM totale et version Python), sans hostname ni identifiant matériel. Un test HTTP bout-en-bout avec backend Ollama simulé vérifie la forme du fichier smoke et l'absence de prompt/réponse dans l'artefact ; ce test valide le contrat uniquement, pas une inférence réelle. Il s'agit d'une vérification de cohérence déclarative du backend local, non d'une attestation cryptographique de la mémoire GPU/CPU ni d'une preuve de chargement des poids ; un backend compromis ou une course de changement/restauration du tag demeure possible. La version libre reste documentaire. Les essais HTTP du SHA c2a93e5 restent des preuves historiques de cet ancien contrat, et ne valident pas ce nouveau contrôle. RCS-91, la ratification du modèle et la recette Ollama autorisée restent exigées ; aucun appel payant activé, brouillon conservé.


## Métadonnées de reproductibilité — complément 06/12/2026

Le fichier `evidence/smoke.json` ajoute les informations matérielles minimales non identifiantes (`os`, `architecture`, `cpu_logical_count`, `ram_total_mb`) et `python_version`. Le test `test_real_http_live_smoke_contract_with_local_backend_stub` parcourt réellement les deux interfaces HTTP locales et vérifie que le smoke ne persiste ni le prompt ni la réponse. Le backend utilisé par ce test est simulé : il ne doit jamais être cité comme preuve d'inférence live. La preuve attendue reste une exécution `--allow-live` contre Ollama réellement démarré sur la machine autorisée après validation RCS-91.
