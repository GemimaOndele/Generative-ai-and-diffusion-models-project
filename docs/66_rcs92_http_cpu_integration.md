# RCS-92 — intégration HTTP réelle isolée

Le script scripts/rcs92_http_cpu_integration.py exerce le service de la PR #55 au SHA c2a93e57879f9d88924ccb6f3d4f60737109a4f5 sans modifier cette branche. Un adaptateur Ollama-compatible de test appelle réellement les deux modèles CPU précédemment épinglés, un par job, sur la fixture fixe du service. L'adaptateur n'est pas Ollama et n'est pas proposé comme runtime de production. Les processus sont liés exclusivement à loopback ; le worker interdit les connexions réseau après acquisition des poids. Aucun appel de fournisseur payant, aucune donnée patient, aucun prompt ni réponse sauvegardés. Les quatre refus sont vérifiés avant le premier appel modèle. Le résultat doit contenir healthz/readyz/generate, trace, temps HTTP, temps de génération et nombre d'appels. L'exact-match de cette instruction jouet n'est pas un verdict scientifique. Le fichier produit ne remplace ni le gel RCS-81 ni la recette de l'environnement cible ; aucune approbation indépendante ou activation distante n'est déduite.

## Résultats effectivement observés — 06/12/2026

[Recette 47628614731](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47628614731) : deux jobs réussis, deux générations HTTP réelles, quatre refus préalables par modèle. Métadonnées exactes dans governance/rcs92/http_cpu_A.json et http_cpu_B.json.

| Modèle | HTTP health/ready/generate | Chargement (ms) | Génération (ms) | Aller-retour HTTP (ms) | Tokens générés | Exact-match jouet |
|---|---|---:|---:|---:|---:|---|
| A — HuggingFaceTB/SmolLM2-135M-Instruct | 200/200/200 | 324.074 | 844.511 | 4808.46 | 22 | Non |
| B — Qwen/Qwen2.5-0.5B-Instruct | 200/200/200 | 683.532 | 1436.821 | 6162.973 | 10 | Oui |

Les délais incluent le démarrage du worker et des longueurs de sortie différentes. N=1 par modèle, pas de p95 ni de conclusion qualité, pas de benchmark scientifique gelé. Aucun appel payant. Le service #55 est exécuté inchangé sur loopback, via adaptateur de test compatible avec son contrat Ollama, non Ollama lui-même. Pas d'activation publique ni de fusion de #55/#56.
