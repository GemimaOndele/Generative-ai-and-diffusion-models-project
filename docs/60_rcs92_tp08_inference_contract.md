# RCS-92 — Contrat d'inférence locale TP08

**État : incrément préparatoire et testable ; aucune inférence réelle n'est revendiquée par ce commit.** Ce livrable prépare les endpoints et les contrôles du ticket. Il ne remplace pas la décision de topologie RCS-91, la validation des droits/modèle, ni une exécution réelle sur environnement autorisé.

## Périmètre

- Service HTTP Python standard-library, bind loopback uniquement (`127.0.0.1` par défaut).
- `GET /healthz` : disponibilité du processus.
- `GET /readyz` : configuration complète, autorisation explicite et présence du modèle exact sur Ollama local ; sinon HTTP 503.
- `POST /v1/generate` : appel unique à `POST /api/generate` du backend Ollama local ; réponse avec modèle, version déclarée, latence, `trace_id`, compteur d'appels et tokens si fournis.
- Refus par défaut si le backend n'est pas loopback HTTP, si le modèle/version manquent, si `TP08_ENABLE_INFERENCE` ou `TP08_DATA_AUTHORIZED` ne valent pas `1`, ou si la catégorie est sensible/hors périmètre.
- Les prompts, réponses et en-têtes ne sont jamais journalisés. Le script smoke n'enregistre ni prompt ni réponse.

## Configuration explicite

```bash
export TP08_MODEL='nom:tag-exact'
export TP08_MODEL_VERSION='checkpoint-ou-version-verifiee'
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

Sans `--allow-live`, le smoke ne fait aucune génération. Avec ce drapeau, il envoie uniquement un prompt synthétique fixe et enregistre les métadonnées de la réponse, sans prompt ni texte généré. La preuve ne devient PASS qu'après HTTP 200, réponse non vide, modèle et trace réels. Un modèle mocké dans les tests valide uniquement le contrat logiciel.

## Limites / critères encore ouverts

- RCS-91 est une dépendance bloquante : choix A/B/C, topologie, sécurité et budget doivent être décidés avant l'activation.
- Le modèle doit être réellement téléchargé et sa version/checkpoint vérifiée ; le champ version est une déclaration de configuration, pas une attestation cryptographique.
- `evidence/smoke.json` doit être généré sur la machine autorisée après une inférence réelle. Le fichier du smoke ne prouve ni qualité métier ni validation clinique.
- RCS-93 (charge), RCS-94 (reprise) et RCS-95 (décision globale) restent séparés.
- Pas de données patients, pas de connexion à un équipement, pas de commande machine, pas d'exposition réseau ni de déploiement production.

## Fichiers

- `src/tp08_service.py` : service local et adaptateur Ollama.
- `scripts/tp08_smoke.py` : vérification health/readiness et preuve minimale sans contenu prompt/réponse.
- `tests/test_tp08_service.py` : contrôles d'autorisation, loopback, readiness, trace et refus.
