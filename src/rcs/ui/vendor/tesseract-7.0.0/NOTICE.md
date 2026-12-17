# OCR local — composants tiers figés

Servis par `demo_api.py` sous `/vendor/tesseract-7.0.0/` avec contrôle SHA-256 ; exécutés uniquement dans le navigateur de l'utilisateur (aucune image envoyée au serveur ni à un tiers).

| Fichier | Paquet npm | Version | Licence |
|---|---|---|---|
| `tesseract.min.js`, `worker.min.js` | `tesseract.js` | 7.0.0 | Apache-2.0 |
| `tesseract-core-simd-lstm.js`, `.wasm` | `tesseract.js-core` | 7.0.0 | Apache-2.0 |
| `fra.traineddata.gz` | `@tesseract.js-data/fra` (`4.0.0_best_int`) | 1.0.0 | paquet MIT ; modèle tessdata_best (Google) Apache-2.0 |
| `eng.traineddata.gz` | `@tesseract.js-data/eng` (`4.0.0_best_int`) | 1.0.0 | paquet MIT ; modèle tessdata_best (Google) Apache-2.0 |

Sources : https://github.com/naptha/tesseract.js, https://github.com/tesseract-ocr/tessdata_best.
