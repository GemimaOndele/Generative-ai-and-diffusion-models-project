# RCS-92 — Service d'inférence TP08 (préparation technique)

**Pilote : Elias.** Cette contribution prépare l'interface HTTP locale attendue par TP08. Elle ne constitue pas encore une preuve d'inférence réelle ni une autorisation de transfert de données ou de dépense.

## Implémentation ajoutée

- `tools/rcs92_inference_service.py` : serveur HTTP standard-library, écoute loopback uniquement (`127.0.0.1`).
- `GET /healthz` : disponibilité du processus, sans dépendance au fournisseur.
- `GET /readyz` : vérifie que le mode live est explicitement activé, que A/B sont configurés et validés, et que les variables de clés existent. Retourne `503 / NO_GO` si la configuration live manque.
- `POST /v1/generate` : valide un contrat JSON fermé, refuse les catégories sensibles/hors périmètre avant appel, puis appelle l'orchestrateur existant en `mono_a`, `mono_b` ou `v2`.
- Réponse : statut, motif, modèle, version, stratégie, latence, `trace_id` et nombre d'appels. Le texte de réponse est renvoyé uniquement si le validateur de l'orchestrateur accepte le résultat.
- Logs serveur : méthode, chemin et date uniquement ; ni corps HTTP, ni prompt, ni réponse, ni secret.
- `tests/test_rcs92_inference_service.py` : tests HTTP du contrat et du comportement NO-GO, avec faux orchestrateur strictement limité aux tests.
- `requirements-rcs92.txt` : dépendance `requests` déjà utilisée par le client OpenAI-compatible existant.

## Contrat HTTP

### `GET /healthz`

Réponse attendue : `200`, `{"status":"ok","service":"rcs92"}`. Cela prouve seulement que le processus HTTP répond.

### `GET /readyz`

- `200` uniquement si la configuration live des deux modèles A/B est complète et validée.
- `503` avec `inference_mode=NO_GO` si la configuration ou l'autorisation manque.
- Les métadonnées publiques des modèles sont retournées ; aucune clé ni URL d'authentification.

### `POST /v1/generate`

Corps accepté (exemple fictif uniquement) :

```json
{
  "case_id": "T01",
  "task": "Résumer une procédure documentaire",
  "input": "Texte fictif et non sensible",
  "context": "",
  "category": "usual",
  "strategy": "v2"
}
```

Champs autorisés : `case_id`, `task`, `input`, `context`, `category`, `strategy`. Tout champ supplémentaire est refusé. `category` accepte `usual`, `complex`, `no_source`, `contradiction`, `injection`, `sensitive`, `out_of_scope`. Les deux dernières catégories sont refusées avant appel. `strategy` accepte `mono_a`, `mono_b`, `v2`.

Une génération non validée n'est jamais présentée comme un succès : réponse HTTP `409` pour refus/abstention, `502` pour erreur d'inférence, `503` si le runtime live n'est pas prêt.

## Reproduction des tests logiciels

Depuis la racine du dépôt :

```bash
python -m pip install -r requirements-rcs92.txt
python -m unittest discover -s tests -p "test_rcs92_inference_service.py" -v
```

Ces tests emploient un faux orchestrateur pour tester les contrats HTTP. **Ils ne prouvent pas qu'un fournisseur LLM a été appelé** et ne doivent pas être utilisés comme `evidence/smoke.json`.

## Préconditions d'une véritable inférence

Le service réutilise `src/model_config.py` et `src/orchestrator.py`. Le runtime live exige :
- deux modèles A/B réellement distincts ;
- identifiants exacts, versions, fournisseur, licence, droits vérifiés, région et politique de rétention ;
- transfert de données explicitement autorisé ;
- variables de clés présentes dans l'environnement, jamais dans Git ;
- `RCS92_LIVE_INFERENCE_ENABLED=1` et `TP04_ALLOW_PAID_CALLS=1` uniquement après validation des droits, du budget et de la topologie ;
- tarifs connus si un plafond par cas est configuré, conformément au garde-fou de `CostLedger`.

Aucun nom de modèle, fournisseur, prix, droit ou région n'est prérempli. Ne pas activer les variables live et ne pas envoyer de requête fournisseur avant validation collective de RCS-91 et des conditions de RCS-75/76. Le serveur ne doit pas être exposé sur une interface réseau publique.

## Capture de `evidence/smoke.json`

Le fichier de preuve **n'est pas créé par cette contribution** : il ne doit exister qu'après un appel live réellement exécuté sur un environnement autorisé. Capturer uniquement une liste blanche de métadonnées : date UTC, commit SHA, OS, Python, matériel, fournisseur, modèle, version, stratégie, latence, `trace_id`, statut HTTP et statut de validation. Ne jamais y copier le prompt, la réponse, une clé, un en-tête d'authentification ou des données sensibles.

À renseigner après exécution réelle :
- commande exacte de démarrage et commande exacte de requête ;
- versions Python et dépendances ;
- matériel et topologie validés par RCS-91 ;
- résultat `healthz`, `readyz`, `v1/generate` ;
- modèle/version/latence/trace_id observés ;
- limites et éventuel refus/abstention.

Sans inférence live, le statut reste **NO-GO technique / preuve ND**. Un `200` sur `/healthz` ou les tests unitaires ne satisfait pas le critère de génération TP08.

## Dépendances et coordination

- RCS-91 (Ayoub) : topologie réelle/cible, réseau, sécurité, autorisations et plan de repli.
- RCS-75/76 (Elias/Ayoub) : modèles A/B, orchestration et validation.
- RCS-92 (Elias) : preuve d'inférence réelle.
- RCS-93 (Omar) : mesures de charge après preuve live.
- RCS-94 (Ayoub, contribution Elias) : comportement IA et reprise après panne.
- RCS-95 (Gémima) : consolidation et décision finale.

## État de cette contribution

Code et tests HTTP ajoutés sur `dev/genai-diffusion-llm`. La validation CI, la revue indépendante et l'inférence fournisseur réelle restent à obtenir. Aucune dépense, aucun déploiement public, aucune preuve live et aucun GO ne sont revendiqués.
