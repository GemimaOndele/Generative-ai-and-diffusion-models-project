# RCS-94 — État consolidé au 18/12/2026

La campagne Windows du 18/12 est intégrée à main par la PR #99 (d8a956d), après revue Omar. Elle remplace les états ND historiques pour le seul périmètre Ollama Windows dédié, hors Compose. Les sections historiques ci-dessous décrivent les préconditions et le protocole initial, non l'état actuel.

- Campagne 1 : non concluante (HTTP 409 avant et après arrêt).
- Campagne 2 : baseline HTTP 200, arrêt du moteur dédié, health 200, readiness 503, aucune génération pendant indisponibilité, puis redémarrage et génération HTTP 200 au deuxième essai (premier HTTP 409). Nouvelle trace distincte.
- RTO observé 10,353 s ; durée totale 17,171 s. Seuil 60 s proposé mais non ratifié ; aucun SLO déclaré.
- Cause injectée : arrêt volontaire du moteur dédié ; cause des refus 409 non établie. Stratégie autorisée : attente/refus, sans repli distant automatique. Destinataires proposés : Ayoub, Elias, Gémima, Aminata.
- Preuves : [campagne Windows](../evidence/rcs94/2026-12-18/windows_recovery_summary.md). Compose, alerte automatique et indépendance du Plan 1 restent non attestés. Aucun GO clinique.

---

# Historique — Deux preuves distinctes (état du 17/12/2026)

Le relevé ci-dessous prévaut sur les mentions historiques « NON EXÉCUTÉE » uniquement pour le périmètre Azure. L'essai de panne Ollama n'a pas encore été exécuté.

| Périmètre | Preuve / critère | Résultat et décision |
|---|---|---|
| Azure (application et PostgreSQL) | Arrêt/redémarrage de la révision applicative, retour de l'API authentifiée et relecture de la préférence persistée | **PASS sur le périmètre applicatif/BDD** : 18 522 ms (18,522 s ≤ 60 s), préférence de volume 37 retrouvée puis restaurée à 80. Résultat opérateur rapporté dans [RCS-91](https://gemimakerenondelepourou.atlassian.net/browse/RCS-91), confirmé comme preuve complémentaire par Ayoub (WhatsApp transmis par Gémima, 17/12). |
| Ollama (#56, service RCS-92) | Pendant arrêt du backend dédié : /healthz=200, /readyz=503 et refus de génération. Après redémarrage : /readyz=200 et nouvelle inférence valide avec trace_id différent de celui d'avant panne | **ND** jusqu'à l'exécution réelle sur la machine autorisée. Début après 5/5 avis conditionnels au §9 de RCS-91, PR #56 sortie de brouillon, puis contrôle des préconditions et seuils. |

La mesure Azure n'atteste pas l'arrêt d'Ollama, l'isolation du backend ni la génération après panne. Pour Ollama, consigner séparément la durée totale depuis l'arrêt et le RTO depuis le redémarrage jusqu'à la nouvelle génération valide. Le seuil proposé pour ce dernier est 60 s, à ratifier avant mesure. Ne pas déclencher de panne sur Render, Azure ou une infrastructure partagée.

Le runbook prévoit un maintien de l'API métier et un refus/attente si l'inférence est indisponible. Ayoub est pilote de l'essai, Elias vérifie le comportement du modèle. La clôture de RCS-94 dépend des preuves Ollama et de la revue correspondante.

---

# RCS-94 — Procédure de panne contrôlée et reprise TP08

**Préparation — 05/12/2026. Aucune panne ni reprise d'un modèle réel n'a encore été mesurée.** Pilote Ayoub ; coordination Gémima ; Elias pour comportement IA, Aminata pour revue des risques. Dépend RCS-91/92. Ne tester que le service local appartenant au groupe, jamais un système de soins, tiers ou de production.

## Préconditions et sécurité

- Topologie A validée, modèle/version/empreinte, matériel et droit du scénario synthétique documentés ; preuve initiale réelle RCS-92 disponible.
- Identifier le processus/conteneur **du groupe** et la commande de redémarrage exacte avant le test. Ne pas arrêter un service partagé, un processus hospitalier ou une VM non autorisée. En cas de doute, annuler.
- Vérifier les journaux minimisés, conserver la config et le SHA ; prévenir les membres qui utilisent ce service. Aucun prompt, réponse, secret ou donnée privée dans la preuve. Horloge UTC et chronomètre monotone.
- Sur la PR #56 (implémentation canonique), seul le scénario synthétique versionné est autorisé ; pas de saisie libre. La topologie de déploiement reste soumise à la validation RCS-91. Adapter les commandes au lancement local réellement validé.

## Séquence avant / pendant / après

| Phase | Action à réaliser après accord | Résultat attendu | Preuve |
|---|---|---|---|
| Avant | Exécuter smoke autorisé sur API locale (health/readiness/inférence) | 200/200, modèle exact, nouvelle trace | SHA, UTC, modèle/version, trace, statut et latence |
| Début | Noter t0, arrêter uniquement le moteur local dédié | Interruption contrôlée | commande exacte, statut du propre processus |
| Pendant | Tester /healthz, /readyz puis smoke sans génération | health 200 si API reste active ; ready 503 ; NO-GO, pas de faux PASS | statuts, raison, absence d'appel |
| Diagnostic | Vérifier statut processus et disponibilité du modèle | cause injectée confirmée ; distinguer toute autre cause supposée | notes et événements minimisés |
| Reprise | Redémarrer le moteur selon procédure validée, attendre readiness avec durée bornée | ready 200 ou échec explicite | t1, statut et temps |
| Après | Nouveau smoke autorisé, même modèle/fixture | inférence non vide, trace différente, même configuration | nouvelle preuve, t2 |
| Bilan | Calculer t2−t0 (reprise métier) et t1−t0 (readiness) | durées mesurées, risque résiduel, décision | JSON agrégé, revue |

Commande de smoke (après validation seulement) : `python scripts/tp08_smoke.py --allow-live --out evidence/smoke_before.json` puis `python scripts/tp08_smoke.py --out evidence/smoke_during.json`, puis `python scripts/tp08_smoke.py --allow-live --out evidence/smoke_after.json`. Exécuter depuis le checkout autorisé de la branche `dev/genai-diffusion-llm` contenant l'implémentation canonique de la PR #56. Ne pas écraser la preuve initiale. Un code de sortie non nul pendant l'interruption est attendu ; le consigner.

## Repli et observabilité

Si le modèle est indisponible : refus/attente et escalade humaine ; aucun appel distant automatique, aucune commande machine. Un fallback vers autre modèle exige autorisation, version, même périmètre et budget. Pour les deux smoke individuels RCS-94 (avant et après panne), conserver le `trace_id` nécessaire à la comparaison. Les exports de campagne RCS-93 restent agrégés et n’incluent aucun `trace_id` individuel, conformément à RCS-91 §10. Métriques de campagne : readiness, nombre d'erreurs, temps de reprise et état métier. Destinataires proposés : Ayoub (exploitation), Elias (modèle), Gémima (coordination), Aminata (risques). Objectif de reprise à fixer avant essai ; aucun SLO déclaré atteint.

## État de preuve

Le [run 47529764416](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47529764416) teste un vrai service HTTP désactivé : health 200, ready 503, NO-GO, aucune tentative d'inférence. C'est uniquement une preuve du mode bloqué ; ce test ne réalise ni arrêt/redémarrage d'un moteur réel ni mesure de reprise. Tous les résultats de la séquence réelle restent ND jusqu'à exécution. Le ticket reste en cours après publication de cette procédure.

---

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

Pour les smoke individuels RCS-94 avant/après : consigner SHA Git, date UTC, environnement, responsable, versions/digests A/B, statuts health/readiness, statut de génération, stratégie, latence, `trace_id`, résultat attendu/observé et relecteur. Ne pas recopier ces identifiants dans un export de campagne RCS-93 : celui-ci ne contient que les mesures agrégées et métadonnées autorisées par RCS-91 §10. Ne jamais stocker prompt, réponse, secret, token d'accès ou données sensibles.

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

**État au 18/12/2026 : panne contrôlée et reprise live observées sur Windows, hors Compose.**

Voir [preuves et limites](../evidence/rcs94/2026-12-18/windows_recovery_summary.md). Première campagne non concluante ; deuxième campagne : baseline PASS, health 200, readiness 503, puis readiness 200 et génération PASS au deuxième essai après redémarrage. RTO observé 10,353 s, incident total 17,171 s. Seuil 60 s proposé, non ratifié indépendamment. Le premier HTTP409 après redémarrage reste un risque résiduel ; aucune protection désactivée. Les tentatives successives constituent une variante opérateur du protocole à essai unique ci-dessus. Alerte automatique, indépendance du Plan 1 et revue indépendante non attestées par cette campagne. Aucun SLO production ni GO clinique.
