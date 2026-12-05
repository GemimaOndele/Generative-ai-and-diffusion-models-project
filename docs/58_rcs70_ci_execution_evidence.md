# RCS-70 — preuve d'exécution synthétique du 05/12/2026

**Périmètre : expérimentation technique sur signaux artificiels uniquement.** Aucun dispositif médical, aucune donnée patient, aucune validation clinique ni conclusion de supériorité générale. Cette preuve est distincte de la campagne C3 à geler dans RCS-69.

## Provenance vérifiée dans GitHub Actions

- Commit du rejeu : `46b300b973964929d24597699dd5501fc59d3003`.
- [Run 47522571841](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47522571841), [job 145681977951](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47522571841/job/145681977951), conclusion success, le 05/12/2026 à 13:00 UTC.
- Commande réellement exécutée : `python -m experiments.rcs69_diffusion_numpy --seed 42 --updates 250 --json artifacts/rcs69_synthetic_poc.json`.
- Python 3.11.18, NumPy 2.4.6 ; 6 tests réussis, dont mise à jour des poids et reproductibilité des métriques.
- Artifact GitHub n°15933607442, RCS69-SYNTHETIC-ONLY-diffusion-report, expiration 19/12/2026, SHA-256 du ZIP : `66c130368ac5cdc154d655f418fe85750f8899b31071aa2daeee3a097d123cea`.
- `governance/rcs70/ci_replay_47522571841.json` conserve le JSON extrait de la sortie du job (reformaté, pas une copie binaire ni un hash du ZIP). Les logs et métadonnées du run ont été consultés directement ; l'archive de l'artefact elle-même n'a pas été téléchargée.

## Résultats observés

| Indicateur | Valeur |
|---|---:|
| Seed | 42 |
| Pas DDPM / mises à jour | 24 / 250 |
| Entraînement normal / validation normale | 320 / 96 |
| Test normal / anomalie artificielle | 64 / 64 |
| MSE début / fin | 1,033641 / 0,184611 |
| Temps d'entraînement rapporté par le script | 0,036 s |
| Échantillons générés / finis | 3 / oui |
| F1 baseline MAD | 0,5743 |
| F1 débruiteur appris | 0,9771 |

Hash du dataset généré : `06387406be63b8243352a0270794f4d1e132b9cd678690fd9d029192a10631da`. Le hash historique du 21/11 diffère ; l'environnement NumPy diffère également. La cause précise du changement de hash n'est pas établie : ne pas affirmer l'identité binaire des datasets entre ces deux exécutions. Les métriques rapportées sont identiques, ce qui ne remplace pas une analyse multi-seeds.

## Décision de revue

Le rejeu GitHub démontre l'exécution effective du démonstrateur DDPM et la disponibilité d'un rapport. Il complète le manifeste structurel RCS-70, qui demeure conservé sans modifier ses garde-fous. RCS-70 peut être examiné pour clôture sur le périmètre de preuve technique synthétique après revue indépendante ; le gel C3, les résultats confirmatoires et l'application biomédicale restent exclus de cette conclusion. Gémima a contribué au code initial : ne pas compter sa seule revue comme validation indépendante. Demander à un membre n'ayant pas réalisé cette preuve de vérifier le run, les limites et le rapprochement du JSON. Pas de GO scientifique ou clinique.

## Rejeu déjà couvert par la revue indépendante de la PR #45

PR #45, SHA `d913204647240c9cc5083811229af8f93346eb79`, approuvée par Aminata et Ayoub sur ce SHA. Aminata limite explicitement son approbation au contrôle logiciel et au rejeu CI de 20 mises à jour. [Run 45890937918](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/45890937918), job 140153138429 : exécution et contrôle de l'artefact réussis. Le JSON réellement imprimé par la commande DDPM (et non la fixture du test de manifeste) est conservé dans `governance/rcs70/ci_replay_45890937918.json`.

| Indicateur | 20 mises à jour | 250 mises à jour |
|---|---:|---:|
| Seed | 42 | 42 |
| Hash des signaux générés | identique aux deux runs | identique aux deux runs |
| MSE fin | 0,636329 | 0,184611 |
| Temps entraînement rapporté (s) | 0,005 | 0,036 |
| F1 baseline MAD | 0,5743 | 0,5743 |
| F1 débruiteur appris | 0,1867 | 0,9771 |
| Faux négatifs | 57/64 | 0/64 |
| Échantillons finis | 3 | 3 |

Le premier résultat constitue un échec technique instructif : le faible nombre de mises à jour peut expliquer un apprentissage insuffisant, mais la causalité n'est pas isolée. Les deux rejeux portent sur le même jeu artificiel connu ; ce n'est pas une nouvelle campagne prospective. L'analyse C3 de l'échec peut réutiliser ces constats historiques en les qualifiant comme tels ; ne pas choisir un seuil sur les cas de test. L'approbation de #45 couvre le rejeu de 20 mises à jour, pas le rapport supplémentaire du 05/12. Le gel de 8–10 cas en amont et le protocole de comparaison du C3 (RCS-69/71) ne sont pas déclarés réalisés. Maintien du statut RCS-70 en revue jusqu'à décision explicite sur ce périmètre et preuve requise.
