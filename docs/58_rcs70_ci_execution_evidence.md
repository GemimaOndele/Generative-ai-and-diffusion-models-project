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
