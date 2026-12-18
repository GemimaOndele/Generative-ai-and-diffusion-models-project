# RCS-94 — panne contrôlée Windows

Transcription du journal opérateur du 18/12/2026, commit testé c2f8578. Ollama dédié 11435, API loopback 18081, T01 mono_a Qwen2.5:0.5b. Pas de Compose dans cet essai Windows.

- Avant : PASS HTTP200, 1408.357 ms, trace 68e1b24a-a9fc-4d1d-8e80-470966661017.
- Arrêt du processus dédié à 11:40:10.0044226 UTC. Cause confirmée : arrêt volontaire du backend. Health200 à 11:40:12, ready503 à 11:40:14, local_model_unavailable, NO_GO. Smoke sans inférence.
- Redémarrage : première tentative HTTP409, trace 30f1ace6-f190-48eb-a7e8-c5bdce343371 ; deuxième PASS HTTP200, 1402.149 ms, trace 61c8efc5-cbac-4385-ab03-23da0d3c26fd.
- Récupération 10.3532532 s depuis lancement du redémarrage, incident total 17.1708658 s. Objectif expérimental proposé 60 s respecté.

Premier essai antérieur non concluant (baseline et reprise HTTP409) conservé dans Jira 11335–11336. Risque résiduel : abstention au premier appel après démarrage, cause exacte ND, qualité métier insuffisante. Refus sécurisé conservé, pas de repli externe. Alerte automatique et destinataires non testés. Aucun SLO production ni GO clinique. JSON originaux à joindre ; cette note ne prétend pas être un journal brut.
