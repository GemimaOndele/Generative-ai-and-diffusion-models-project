# CM03 — Première preuve GenAI · RCS-69 à RCS-73

**État au 05/12/2026 : preuve technique synthétique exécutée et incident analysé ; campagne C3 prospective non gelée.** Durée pédagogique : 60 minutes. Ce compte rendu ne vaut pas validation clinique.

## Hypothèse / portée

Un MLP entraîné à prédire le bruit d'une diffusion gaussienne pourrait réduire les erreurs de détection par reconstruction par rapport à la baseline MAD. L'hypothèse concerne des sinusoïdes artificielles et anomalies injectées ; aucune télémétrie biomédicale autorisée n'est disponible ici.

## Cas gelés (00–10 min)

`planning/rcs69_prospective_candidate.json` contient 10 cas candidats distincts ; gel collectif non réalisé. Les deux rejeux ci-dessous concernent le jeu généré par le code, historique : 320 normales train, 96 normales validation, 64 normales et 64 anomalies test. Ne pas les présenter comme l'exécution des 10 cas C3 préalablement gelés.

## Génération minimale (10–25 min)

`experiments/rcs69_diffusion_numpy.py` : q_sample, MLP epsilon appris avec Adam, échantillonneur inverse DDPM, seed 42, 24 pas, Python 3.11.18, NumPy 2.4.6. Dataset SHA-256 `06387406be63b8243352a0270794f4d1e132b9cd678690fd9d029192a10631da` dans les deux rejeux. Trois échantillons finis par rejeu ; pas de quatrième sortie revendiquée.

| Mesure / calcul | 20 updates (rejeu #45) | 250 updates (rejeu #53) |
|---|---:|---:|
| MSE fin entraînement (calculé) | 0,636329 | 0,184611 |
| Temps entraînement (mesuré par script, s) | 0,005 | 0,036 |
| Échantillons finis (calculé) | 3 | 3 |
| F1 débruiteur (calculé) | 0,1867 | 0,9771 |
| F1 baseline MAD (calculé) | 0,5743 | 0,5743 |
| FN débruiteur / 64 anomalies (calculé) | 57 | 0 |
| FP débruiteur / 64 normales (calculé) | 4 | 3 |

## Baseline (25–40 min)

MAD sur les mêmes entrées générées, seuil au 95e percentile des normales de validation, séparé du test. TP=29, FP=8, TN=56, FN=35. Les JSON de sortie réels et leurs références de commit/run sont archivés dans `governance/rcs70/ci_replay_45890937918.json` et `governance/rcs70/ci_replay_47522571841.json`. [Rapport détaillé](58_rcs70_ci_execution_evidence.md). Ce sont des preuves historiques ; aucune statistique multi-seeds, supériorité générale, énergie ou coût réel n'est établi.

## Incident et correction (40–55 min) — RCS-72

**Incident reproductible** : avec 20 updates, le débruiteur manque 57 des 64 anomalies artificielles (rappel 0,1094), et son F1 est inférieur à MAD. Reproduire sur la version de la PR #45, SHA `d913204647240c9cc5083811229af8f93346eb79`, `python -m experiments.rcs69_diffusion_numpy --seed 42 --updates 20 --json /tmp/rcs70-run.json`. [Run vérifié](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/45890937918).

**Hypothèse testable de correction** : le faible nombre d'updates peut limiter l'apprentissage. Avant une nouvelle campagne, fixer deux budgets 20/250, au moins trois seeds, train/validation/test indépendants, seuil appris uniquement sur validation, critères F1/rappel et faux positifs, mêmes jeux par paire. Rejeter l'hypothèse si l'amélioration du rappel ne se reproduit pas ou si les faux positifs dépassent la limite fixée avant test. La comparaison historique à 250 updates est un indice, pas une confirmation causale ni une optimisation autorisée sur le futur test.

**Décision fondée sur résultats** : NO-GO pour l'utilisation du débruiteur 20 updates comme détecteur fiable ; conserver MAD comme référence et l'expérience 250 updates comme démonstrateur technique synthétique A_TESTER. Ne pas déployer sur équipement médical. Risques : faux négatifs, faux positifs, transfert de domaine, dépendance seed et données. Une alerte reste candidate à examiner humainement.

## Décision et dépôt (55–60 min)

A_TESTER pour le C3 confirmatoire. RCS-69 : geler les cas, données, versions et critères avant nouvelle expérience ; RCS-70 : preuve de génération synthétique disponible, revue du dossier ; RCS-71 : comparaison prospective ; RCS-72 : rapport incident/hypothèse/décision prêt pour revue Omar, pilote Aminata, contribution Gémima ; RCS-73 : synthèse finale après preuves. Aucun GO biomédical. [Rejeu 250 updates](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47522571841). PR #53 et README relient les preuves.
