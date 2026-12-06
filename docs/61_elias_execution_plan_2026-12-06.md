# RoboCare Sentinel — plan d'exécution Elias (06/12/2026)

Ce document sépare les preuves déjà présentes des critères encore ouverts. Il ne vaut ni validation collective, ni approbation de PR, ni autorisation d'activer une inférence live.

## 1. RCS-92 — TP08, service d'inférence

### État vérifié
- Ticket Jira RCS-92 : **En cours**, pilote Elias, échéance enregistrée au 09/12/2026.
- RCS-75 et RCS-76 sont terminés ; RCS-91 reste **En cours** et bloque l'activation live.
- PR #55 est ouverte en brouillon, de `feature/RCS-92-tp08-inference` vers `dev/genai-diffusion-llm`. Elle porte l'adaptateur Ollama local, l'activation par défaut désactivée, les fixtures synthétiques bornées, les contrôles loopback/Host/Origin, le refus des redirections, le contrôle du manifeste et le smoke minimisé. Le commit annoncé est `bff280e`; le workflow dédié rapporte 19/19 tests et compilation réussis.
- PR #56 est ouverte en brouillon, de `dev/genai-diffusion-llm` vers `main`. Elle porte une autre implémentation du service, raccordée à l'orchestrateur A/B/V2 existant. Sa revue du 06/12 laisse quatre fils non résolus.

### Points de revue encore ouverts sur #56
1. Le client fournit librement `task`, `input` et `context`, et choisit `category` : remplacer cela par des IDs de fixtures versionnées côté serveur ; dériver le contenu depuis ces fixtures et refuser toute divergence avant le chargement du runtime.
2. Valider `Origin` exactement (schéma, hôte, port) ; le contrôle de `Host` seul ne suffit pas.
3. Interdire toute destination distante dans ce service TP08 et ne pas activer le chemin OpenAI-compatible payant (`allow_paid_calls` / `TP04_ALLOW_PAID_CALLS`). Prévoir un adaptateur local dédié.
4. Faire de `/readyz` une vraie vérification de disponibilité et d'identité du modèle, ou distinguer clairement « configuré » de « prêt ».

### Stratégie d'intégration proposée
- Conserver #55 comme référence pour la frontière de sécurité locale et le contrat de preuve.
- Ne pas fusionner #56 en l'état. Réutiliser uniquement les éléments A/B/V2 utiles après leur adaptation aux fixtures serveur, au loopback strict et au mode sans fournisseur payant.
- Garder une seule implémentation canonique de `/healthz`, `/readyz` et `/v1/generate` ; éviter de maintenir deux services TP08 concurrents.
- Ordre de passage : décision RCS-91 et droits/modèles ; convergence technique #55/#56 ; tests de non-régression et CI sur le diff final ; revue indépendante d'Ayoub/Omar ; exécution Ollama réelle autorisée ; génération de `evidence/smoke.json` sans prompt ni réponse.
- Ne pas passer la PR en « Ready », ne pas fusionner et ne pas activer l'inférence avant ces gates.

### Critères TP08 à produire
- `/healthz` : processus joignable.
- `/readyz` : modèle réellement disponible et identité/digest cohérents ; une simple présence de variables ne suffit pas.
- `/v1/generate` : inférence réelle sur fixture autorisée, avec modèle/version, latence et trace ID.
- `evidence/smoke.json` : métadonnées minimisées, aucun prompt, aucune réponse, aucun secret.
- Si l'environnement autorisé ou le modèle manque : résultat explicite NO-GO / ND, sans simuler un PASS.

## 2. RCS-61 — baseline mono-LLM

### État vérifié
- Ticket Jira RCS-61 : **Revue en cours**, assigné à Elias ; Ayoub est le binôme et Gémima la relectrice des critères.
- Le code sur `main` contient `src/baseline_mono.py`, `src/run_baseline_mono.py`, `tests/test_baseline_mono.py` et `experiments/rcs61_workload.jsonl`.
- Le workload comporte cinq fixtures M01–M05. Le client actuel est `BaselineMonoClient` / `DemoClient`, sans réseau ; le code réalise deux replays déterministes et compare les digests.
- Les traces et fichiers de sortie portent explicitement `demo_logic_only`. Qualité LLM réelle, latence réseau, coût et CO₂e restent ND. La reproductibilité du client déterministe ne constitue donc pas une preuve d'inférence mono-LLM réelle.

### Travail restant
1. Conserver les cinq fixtures de smoke distinctes du benchmark J2 ; ne pas présenter M01–M05 comme le corpus gelé.
2. Attendre la validation RCS-91 et le protocole commun gelé RCS-74/RCS-81 avant tout run réel sur le workload commun.
3. Utiliser un modèle local autorisé, documenter nom/version/digest/configuration et l'environnement matériel ; aucun fournisseur payant par défaut.
4. Exécuter deux replays indépendants sur exactement les mêmes entrées et la même configuration.
5. Conserver des traces minimisées (trace ID, statut, nombre d'appels, latence réelle, modèle/version, hashes) sans prompts ni réponses sensibles.
6. Séparer explicitement les mesures observées des valeurs ND ; joindre les logs et le résumé au ticket pour revue de Gémima.

## 3. Dépendances d'équipe à suivre
- RCS-91 (Ayoub, En cours) : décision de topologie et frontières de sécurité — gate avant activation TP08.
- RCS-74 (Aminata, En cours) et RCS-81 (Gémima, Revue en cours) : gel du workload et de la métrique commune — gate pour la comparaison scientifique.
- RCS-93 (Omar, À faire) : charge, après autorisation et disponibilité de l'environnement.
- RCS-94 (Ayoub, En cours) : panne/reprise ; contribution Elias sur le comportement IA, après une preuve RCS-92 exploitable.
- RCS-95 (Gémima, En cours) : consolidation coûts/sécurité/GO-NO-GO.

## 4. Prochaine séquence de travail
1. Résoudre les quatre fils de revue de #56 sans perdre les garde-fous de #55.
2. Faire confirmer collectivement RCS-91 et le workload autorisé.
3. Converger les deux PR en une implémentation locale unique et faire relire le diff final indépendamment.
4. Réaliser les deux replays réels pour RCS-61 et la recette Ollama pour RCS-92, uniquement sur l'environnement autorisé.
5. Mettre à jour Jira avec les preuves exactes ; laisser les tickets ouverts tant que leurs critères d'acceptation ne sont pas satisfaits.

## Sources de travail
- [Jira RCS-61](https://gemimakerenondelepourou.atlassian.net/browse/RCS-61)
- [Jira RCS-92](https://gemimakerenondelepourou.atlassian.net/browse/RCS-92)
- [Jira RCS-91](https://gemimakerenondelepourou.atlassian.net/browse/RCS-91)
- [PR #55](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/55)
- [PR #56](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/56)
