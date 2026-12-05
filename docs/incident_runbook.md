# RCS-94 — Procédure de panne contrôlée et reprise TP08

**Préparation — 05/12/2026. Aucune panne ni reprise d'un modèle réel n'a encore été mesurée.** Pilote Ayoub ; coordination Gémima ; Elias pour comportement IA, Aminata pour revue des risques. Dépend RCS-91/92. Ne tester que le service local appartenant au groupe, jamais un système de soins, tiers ou de production.

## Préconditions et sécurité

- Topologie A validée, modèle/version/empreinte, matériel et droit du scénario synthétique documentés ; preuve initiale réelle RCS-92 disponible.
- Identifier le processus/conteneur **du groupe** et la commande de redémarrage exacte avant le test. Ne pas arrêter un service partagé, un processus hospitalier ou une VM non autorisée. En cas de doute, annuler.
- Vérifier les journaux minimisés, conserver la config et le SHA ; prévenir les membres qui utilisent ce service. Aucun prompt, réponse, secret ou donnée privée dans la preuve. Horloge UTC et chronomètre monotone.
- Sur la PR #55 actuelle, seul le scénario synthétique fixe est autorisé ; pas de saisie libre. La topologie Compose/FastAPI n'est pas encore déployée. Adapter les commandes au lancement local réellement validé.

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

Commande de smoke (après validation seulement) : `python scripts/tp08_smoke.py --allow-live --out evidence/smoke_before.json` puis `python scripts/tp08_smoke.py --out evidence/smoke_during.json`, puis `python scripts/tp08_smoke.py --allow-live --out evidence/smoke_after.json`. Exécuter depuis le dépôt contenant la PR #55 intégrée ou son checkout de test autorisé. Ne pas écraser la preuve initiale. Un code de sortie non nul pendant l'interruption est attendu ; le consigner.

## Repli et observabilité

Si le modèle est indisponible : refus/attente et escalade humaine ; aucun appel distant automatique, aucune commande machine. Un fallback vers autre modèle exige autorisation, version, même périmètre et budget. Métriques : readiness, nombre d'erreurs, temps de reprise, trace_id et état métier. Destinataires proposés : Ayoub (exploitation), Elias (modèle), Gémima (coordination), Aminata (risques). Objectif de reprise à fixer avant essai ; aucun SLO déclaré atteint.

## État de preuve

Le [run 47529764416](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47529764416) teste un vrai service HTTP désactivé : health 200, ready 503, NO-GO, aucune tentative d'inférence. C'est uniquement une preuve du mode bloqué ; ce test ne réalise ni arrêt/redémarrage d'un moteur réel ni mesure de reprise. Tous les résultats de la séquence réelle restent ND jusqu'à exécution. Le ticket reste en cours après publication de cette procédure.
