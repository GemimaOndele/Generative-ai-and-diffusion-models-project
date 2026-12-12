# Expérience acoustique réelle — MIMII, ventilateur industriel ID 06

Source figée : [CSV de caractéristiques](https://raw.githubusercontent.com/WSU-AI-in-ME/ai-in-me-1/8ad4f4bf0a4a7e506b9660e94d31f4b2310e2b47/data/mimii/features/lab07/lab07_features.csv). Dataset MIMII public 1.0, DOI 10.5281/zenodo.3384388 ; Purohit et al. (Hitachi, 2019), sous-ensemble et caractéristiques WSU. CC BY-SA 4.0 : https://creativecommons.org/licenses/by-sa/4.0/. Le fichier de résultats dérivé conserve cette licence. Aucun WAV supplémentaire distribué.

Calcul réel sur 70 lignes récupérées depuis GitHub : 30 normales pour ajuster les moyennes et écarts-types, 20 pour choisir un seuil parmi cinq quantiles d'entraînement, 20 pour le test. Aucune fenêtre du même enregistrement ne traverse les partitions. Score spectral : moyenne des écarts normalisés au carré sur 16 bandes. Baseline : écart normalisé au carré de la moyenne des log-puissances de bandes, et non énergie électrique.

Résultats : spectral accuracy 0,85, AUROC 0,91, TP=10/TN=7/FP=3/FN=0 ; baseline accuracy 0,50, AUROC 0,55, TP=0/TN=10/FP=0/FN=10. Résultats effectivement calculés en JavaScript sur le CSV fourni par le connecteur. Le SHA-256 publié est vérifié lors de l'exécution de la recette Python, pas dans le calcul JavaScript. Reproduction : télécharger le CSV source exact, puis `python experiments/mimii_spectral_baseline.py lab07_features.csv`. Les paramètres ajustés et les résultats sont dans experiments/results/rcs_mimii_spectral_baseline.json.

Limites : seul ventilateur industriel ID 06, test très petit et équilibré artificiellement, pas de généralisation inter-machines, pas de validation biomédicale ou fusion multimodale. Ce modèle n'est pas branché à l'alerte clinique.

Nouvelle source biomédicale candidate : Phan et al., Mendeley Data, DOI 10.17632/dftkpc2vbx.1 (CC BY 4.0), douze CSV de banc d'essai AMBU sans patient. Quatre configurations mécaniques de poumon d'essai, pas des labels de panne. Archive non acquise pendant cette intervention ; aucune métrique inventée.
