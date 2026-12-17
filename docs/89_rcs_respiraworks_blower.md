# RespiraWorks : banc de souffleur, contrôle de cohérence des capteurs

Source : RespiraWorks/Ventilator, révision 6165c82de293d66b71f43040a2f145ab70bb49c0, [fichiers du test](https://github.com/RespiraWorks/Ventilator/tree/6165c82de293d66b71f43040a2f145ab70bb49c0/manufacturing/internals/blower/characterization-tests/20200505). Test documenté le 25 mai 2020, Ethan Chaleff et Bryan Murray, trois vitesses nominales ; fichier LICENSE Apache-2.0 conservé. Les CSV d'origine sont copiés sans modification dans experiments/data/respiraworks_blower. Aucun fichier pickle n'est chargé. Le nom de colonne patient désigne un capteur de pression du banc, pas une personne. Q1 est dérivé de p2 ; aucune unité de débit n'est explicitée dans le README, ni indépendance de Q1. Les intervalles observés ne sont pas assimilés à la fréquence nominale annoncée.

- 21818 tr/min : 288 observations, écart absolu p2/p3 moyen 0.122625 kPa.
- 24000 tr/min : 1515 observations, écart absolu p2/p3 moyen 0.080219 kPa.
- 26666 tr/min : 232 observations, écart absolu p2/p3 moyen 0.095896 kPa.

2035 observations numériques au total. Comparaison prédictive p3=p2 vs p3=p2+biais moyen ajusté uniquement sur les deux autres vitesses ; trois splits laissant une vitesse entière hors entraînement. MAE macro (poids égal par vitesse) : 0.09958 kPa sans correction, 0.098282 kPa avec correction. Cette petite expérience mesure l'accord entre capteurs ; aucune vérité métrologique indépendante, aucun label de panne, aucune validation clinique, aucun seuil de surveillance ni modification des réglages d'un appareil. Les mesures ne sont pas fusionnées avec MIMII ou yVent.

Reproduction : python experiments/respiraworks_blower.py ; vérifie les empreintes Git des CSV, le schéma, la monotonie temporelle, les valeurs finies et les métriques du rapport. Les résultats agrégés sont exposés dans Données & qualité via research_evidence. Les données restent hors entraînement du LLM.
