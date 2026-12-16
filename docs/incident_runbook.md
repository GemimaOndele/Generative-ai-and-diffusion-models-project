# RCS-94 — Runbook d'incident et de reprise du backend local

**Statut : procédure préparatoire, NON EXÉCUTÉE.** Périmètre strict : service pédagogique RCS-92 en loopback et backend Ollama local, sur machine autorisée, avec fixture synthétique. Aucun environnement hospitalier, patient, réseau de dispositif, service public ou ressource payante.

## 1. Conditions préalables

- RCS-91 ratifié ; droits/licences A/B vérifiés et variables d'autorisation configurées.
- Machine isolée, accès console disponible, modèle et digests consignés.
- Service RCS-92 lié à 127.0.0.1 ; Ollama local uniquement ; aucun port publié sur réseau externe.
- Commit SHA/configuration sauvegardés ; fenêtre de test et responsable d'arrêt annoncés.
- Vérification préalable réussie de /healthz, /readyz et une génération synthétique autorisée.
- Aucun test de panne sur un processus partagé ou un backend utilisé par une autre personne.

Si une condition manque : ne pas injecter la panne ; enregistrer ND et maintenir NO-GO.

## 2. Symptômes

| Observation | Interprétation | Réaction |
|---|---|---|
| /healthz = 200 | Le processus HTTP répond ; cela ne prouve pas le backend | Vérifier readiness |
| /readyz = 503 | Configuration ou backend/modèle non prêt | Ne pas générer |
| /v1/generate = 503 | Runtime local indisponible ou identité modèle non vérifiée | Arrêter les requêtes |
| /v1/generate = 502 | Erreur d'exécution ou génération incomplète | Conserver seulement statut/code |
| /v1/generate = 409 | Refus/abstention de la fixture | Ne pas qualifier de succès |
| Digest différent | Identité modèle non conforme | NO-GO immédiat |

## 3. Panne contrôlée — environnement isolé seulement

1. Noter SHA, versions/digests A/B, heure UTC et métadonnées machine.
2. Confirmer une génération de référence avec T01 et une stratégie fixe.
3. Interrompre uniquement le processus Ollama lancé pour cette campagne, depuis son terminal de test (Ctrl-C). Ne pas tuer un PID inconnu, arrêter un service partagé ou modifier le réseau de l'hôte.
4. Vérifier GET http://127.0.0.1:8080/healthz : l'API peut rester vivante. Vérifier GET http://127.0.0.1:8080/readyz : attendu HTTP 503 / état non prêt.
5. Ne lancer aucune génération tant que readiness n'est pas revenue à 200. Une requête diagnostic isolée peut confirmer le refus 503.
6. Redémarrer Ollama selon la procédure approuvée de la machine de test. Vérifier le catalogue local et les digests A/B.
7. Attendre /readyz HTTP 200 / ready. Consigner le délai entre remise en route backend et première readiness valide.
8. Envoyer une seule génération synthétique T01 sur la même stratégie. Attendu : HTTP 200, status=ok, trace_id présent, modèle/version/digest conformes.
9. Relire readiness après génération. Si une condition échoue, classer NO-GO et arrêter.

Le service API n'est pas volontairement arrêté : le scénario cible la panne du backend IA en observant la séparation health/readiness.

## 4. Preuve minimale

Consigner SHA Git, date UTC, environnement, responsable, versions/digests A/B avant/après, statuts health/readiness, statut de la génération, stratégie, latence, trace_id, résultat attendu/observé et relecteur. Ne jamais stocker prompt, réponse, secret, token d'accès ou données sensibles.

Table horodatée à remplir pendant une campagne autorisée :

| Repère | Événement | Horodatage UTC | Preuve minimale |
|---|---|---|---|
| `t0` | Smoke T01 avant panne | ND | `smoke_before.json`, SHA et digests |
| `t_failure` | Arrêt contrôlé d'Ollama | ND | `/healthz`, `/readyz`, `smoke_during.json` |
| `t_restart` | Redémarrage d'Ollama | ND | Action opérateur et version |
| `t_ready` | Première readiness HTTP 200 | ND | Réponse `/readyz` |
| `t2` | Smoke T01 valide après reprise | ND | `smoke_after.json`, nouveau `trace_id` |

Calculer le RTO observé comme `t2 - t_restart` (retour readiness puis génération T01 valide). Les valeurs restent `ND` tant que le test n'a pas été autorisé et exécuté. Ne jamais fabriquer de preuve ni horodatage.

## 5. Critères d'acceptation à ratifier avant essai

- `/healthz` reste 200 si le processus HTTP reste vivant.
- `/readyz` signale HTTP 503 pendant l'indisponibilité backend.
- Aucune génération n'est qualifiée de succès avant retour readiness.
- Après reprise : readiness 200, puis génération réelle T01 valide avec modèle/version/digest attendus.
- Traces minimisées et artefact lié au commit testé.
- Ratifier un seuil de RTO avant campagne ; **proposition à faire approuver : RTO <= 60 s**, mesuré de `t_restart` à `t2`.

Sans seuil ratifié, résultat descriptif uniquement, sans validation de SLO. Une panne simulée par mock ne prouve pas la reprise d'Ollama réel.

## 6. Arrêt / escalade

Arrêter immédiatement en cas d'accès non autorisé, fuite, exposition réseau, digest inattendu, redémarrage non maîtrisé, impact sur un autre utilisateur ou dépense non approuvée. Préserver uniquement les journaux minimisés autorisés et escalader à Ayoub (exploitation), Elias (service), Aminata (sécurité) et Gémima (décision).

Pour le ticket RCS-94, consigner également : **cause probable**, **cause confirmée** (ou `ND`), **risque résiduel**, **stratégie Multi-LLM autorisée** (`repli`, `attente` ou `refus`) et confirmation que le Plan 1 (voie critique locale/edge) reste indépendant d'une indisponibilité LLM.

**État : ND — aucune panne contrôlée ni reprise live revendiquée.**
