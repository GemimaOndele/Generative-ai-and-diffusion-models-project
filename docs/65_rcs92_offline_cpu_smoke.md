# RCS-92 — essai exploratoire CPU isolé (hors TP08 live)

Objectif : vérifier la capacité de génération de deux poids publics sur le runner standard gratuit du dépôt public GitHub, sans API fournisseur, sans clé, sans déployer de service, sans traiter de données de parc ni utiliser les dix cas prospectifs non gelés.

- A : [SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/tree/12fd25f77366fa6b3b4b768ec3050bf629380bac), Apache-2.0, révision 12fd25f77366fa6b3b4b768ec3050bf629380bac.
- B : [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/tree/eaa56b503cc0a8a4d15de1dd8bd2a7e95a716be2), Apache-2.0, révision eaa56b503cc0a8a4d15de1dd8bd2a7e95a716be2.
- Les poids SafeTensors sont contrôlés par SHA-256 selon les pages officielles. Aucun code distant, pickle, clé API ou poids publiés en artefact.
- Une seule instruction originale triviale, identique pour A et B, seed 42, CPU, float32, décodage glouton, 16 nouveaux tokens maximum. Réponse et prompt non journalisés, empreintes et métadonnées seulement. Temps de chargement distinct du temps de génération. Mesure ponctuelle, pas une comparaison de qualité ni de p95.
- Le dépôt est public et les runners standard sont gratuits selon [GitHub](https://docs.github.com/en/actions/reference/runners/github-hosted-runners). Aucun service Render, aucun GPU payant, aucun coût TCO ou CO₂e déduit.
- Ne pas utiliser cette expérience comme evidence/smoke.json du TP08, ni comme gel ou résultat TP04/TP05. Elle ne modifie pas RCS-91 et ne ratifie aucun transfert ni activation de service. RCS-92 exige encore l'API, son modèle réellement prêt, la recette HTTP et la preuve sur environnement autorisé. RCS-74/81 exigent toujours un gel antérieur à la campagne scientifique. Les PR #55 et #56 restent sous responsabilité Elias ; aucun appel payant activé.
- Exécuter uniquement sur l'environnement autorisé, phase fetch puis phase generate avec HF_HUB_OFFLINE=1 et TRANSFORMERS_OFFLINE=1. Les résultats sont dans l'artefact du workflow, uniquement après exécution vérifiée.
