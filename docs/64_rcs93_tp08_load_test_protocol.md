# RCS-93 — Protocole de mesure de charge du service RCS-92

**Statut : préparatoire, NON EXÉCUTÉ.** Aucun résultat de performance n'est revendiqué. Les essais live sont interdits avant ratification RCS-91, vérification des droits/licences A/B et autorisation de la machine locale.

## Hypothèse à pré-enregistrer

Mesurer la capacité du service RCS-92 sur une charge synthétique fixe. Hypothèse : le service conserve sa readiness et traite les requêtes sans erreur aux deux paliers proposés. Ce n'est pas un SLO de production.

Avant le premier essai, faire approuver et horodater le commit SHA, le script, machine/OS/CPU/RAM, runtime Ollama, versions/digests A/B, stratégie, paliers, seuils et timeout. Ne pas modifier le protocole après observation sans versionner une nouvelle campagne.

## Paliers minimaux proposés

| Palier | Concurrence | Requêtes | But |
|---|---:|---:|---|
| 1 | 1 | 12 | Référence séquentielle |
| 2 | 3 | 18 | Concurrence modérée |

Même machine, service, stratégie, paramètres et fixture T01. Exécuter un palier à la fois et laisser le service revenir à un état stable entre deux paliers. Seuils de latence p95, taux d'erreur, débit et ressources à ratifier avant les mesures.

## Mesures et script

scripts/tp08_load_test.py :
- accepte uniquement une URL HTTP loopback ;
- exige --allow-live ;
- vérifie /healthz et /readyz avant le test, puis /readyz après ;
- envoie exclusivement case_id=T01 et la stratégie mono_a, mono_b ou v2 ;
- enregistre un CSV par requête et un JSON agrégé ;
- ne conserve ni prompt, ni réponse, ni secret, ni trace_id individuel.

elapsed_ms est la durée HTTP bout-en-bout client, incluant le trajet et les contrôles côté service. Les percentiles min/moyenne/p50/p95/max sont calculés uniquement sur les requêtes réussies ; les durées des requêtes en échec ou timeout sont publiées séparément et ne dégradent pas artificiellement la latence des succès. Le débit est le nombre de requêtes divisé par la durée murale. Le p95 sur 12 ou 18 échantillons est indicatif, pas une estimation robuste d'un SLO.

## Commandes — après autorisation seulement

    python scripts/tp08_load_test.py --allow-live --strategy mono_a --requests 12 --concurrency 1
    python scripts/tp08_load_test.py --allow-live --strategy mono_a --requests 18 --concurrency 3

Pour mono_b ou v2, refaire les deux paliers dans une campagne séparée. Les sorties horodatées vont sous outputs/ en CSV et JSON.

## Interprétation

À défaut de seuil ratifié, publier les mesures comme observations descriptives uniquement, sans PASS/GO. Toute erreur, perte de readiness ou mismatch de digest entraîne NO-GO pour le palier. HTTP 200 ne vaut pas succès métier.

Deux petits paliers ne valident pas un SLO, une disponibilité continue, une charge hospitalière, la qualité des réponses, la sûreté clinique, ni le coût complet. La latence ne permet pas de déduire énergie ou émissions.

**État : ND — aucun essai live exécuté.**
