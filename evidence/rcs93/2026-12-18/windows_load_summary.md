# RCS-93 — campagne Windows du 18 décembre 2026

Source : sorties JSON communiquées par Gémima après exécution locale ; transcription des agrégats, pas copie des CSV bruts. Commit testé `c2f8578bc528ef006b23f30ef46c4d52592cc5ec`.

Hypothèse préalable : la concurrence augmente la latence. T01 synthétique, mono_a Qwen2.5:0.5b, digest `a8b0c51577010a279d933d14c2a8ab4b268079d44c5c8830c0a93900f1827c67`, plafond 64 tokens selon politique du service. Windows AMD64, 12 CPU logiques, Python 3.12.2, Ollama 0.40.23, RAM et accélération ND. Pause 60 s entre paliers.

| UTC | Concurrence | N | Succès | Erreurs | Durée s | Débit req/s | Moyenne ms | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 11:30:59.619095 | 1 | 12 | 12 | 0 | 18.971 | 0.6325 | 1578.656 | 1552.670 | 1714.174 |
| 11:32:31.203461 | 3 | 18 | 18 | 0 | 23.324 | 0.7717 | 3673.793 | 3776.628 | 4395.929 |

Health et readiness finale HTTP 200 aux deux paliers. Décision A_TESTER. Débit +22.0 %, p95 +156.4 %. Aucun prompt ni réponse stockés par le script. Succès technique, non qualité métier ; p95 fragile, aucun SLO validé, énergie/carbone/coût ND. CSV et JSON originaux annoncés sur le poste opérateur : outputs/rcs93_load_c1.csv/.json et outputs/rcs93_load_c3.csv/.json ; à joindre pour reproductibilité complète.

Mise à jour : les sept fichiers de l’archive opérateur ont été intégrés dans ce dossier avec normalisation du formatage (CSV et JSON). Les CSV ont été comparés aux valeurs de l’archive. Les fichiers publiés ne sont pas des copies binaires certifiées.
