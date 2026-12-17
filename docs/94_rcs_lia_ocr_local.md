# 94 — Lia : lecture du texte des images (OCR local dans le navigateur)

| Champ | Valeur |
|---|---|
| Lot | Lia, premier incrément (cahier de mission Omar, prompt 04 : documents, caméra, OCR) |
| Ticket Jira réutilisé | RCS-21 (personas et décisions du technicien) |
| Branche | `feat/omar-rcs-lia-ocr` (empilée sur UX-03, PR #78) |
| Coût | Aucun service payant ni externe |

## 1. Constat

RoboCare AI (Lia) acceptait les photos (pièce jointe ou caméra) mais n'en lisait que la luminosité, une part de pixels rouges et les codes-barres compatibles ; le texte d'une étiquette, d'un écran d'alarme ou d'un code erreur n'était pas lu (« Aucun OCR général »).

## 2. Changements

- Bouton **« Lire le texte (OCR local) »** sur chaque image jointe ou capturée.
- Moteur **Tesseract 7 (WebAssembly)**, modèles français + anglais (`tessdata_best_int`), chargé à la demande (≈ 6,7 Mo, une fois, mis en cache par le navigateur). L'image est lue **sur l'appareil** : elle n'est envoyée ni au serveur ni à un tiers.
- Résultat affiché comme **contenu non fiable, à vérifier**, avec la confiance moyenne et le temps de calcul. Insertion dans le message uniquement après confirmation (rappel « aucune donnée patient »), limitée à 1 800 caractères.
- Les identifiants de démonstration `SIM-xxx` trouvés dans le texte proposent « Consulter SIM-xxx ».
- Serveur : fichiers figés sous `/vendor/tesseract-7.0.0/` (liste fermée, contrôle SHA-256, `503` en cas d'altération, cache `immutable`). Licences dans `src/rcs/ui/vendor/tesseract-7.0.0/NOTICE.md` (Apache-2.0 / MIT).
- **CSP** : `script-src 'self' 'wasm-unsafe-eval'` (compilation WebAssembly uniquement, pas d'`eval` JavaScript) et `worker-src 'self'`. Aucune autre origine autorisée.
- FR/EN. Le moteur est arrêté à la fermeture de l'assistant.

## 3. Preuves

| Vérification | Résultat (local, 10/12/2026) | Nature |
|---|---|---|
| `tests/test_rcs_lia_ocr_assets.py` (intégrité des 6 fichiers, types, cache, CSP, chemins refusés, fichier altéré → 503) | 4 OK | mesuré |
| `scripts/lia_ocr_recipe.py` (Chromium, étiquette synthétique dessinée par le navigateur) | PASS : texte lu exact sur 4 lignes, confiance moyenne 94 %, 0 requête vers une autre origine, 0 violation CSP | mesuré, **un seul échantillon** |
| Suite pytest complète (hors test Streamlit) | 540 OK, 6 ignorés | mesuré |
| Non-régression navigateur (plateforme, navigation pro, UX-01/02/03/04) et charge | PASS | mesuré |

## 4. Limites

- **Pas un banc d'essai de précision** : une seule étiquette imprimée synthétique. Écriture manuscrite, reflets, écrans courbes, faible lumière et photos floues non évalués.
- Nécessite WebAssembly SIMD (navigateurs récents) ; sinon message « lecture locale indisponible ».
- Temps du premier chargement dépendant du réseau et de l'appareil (non mesuré sur mobile réel).
- Le texte lu n'est jamais interprété automatiquement comme un diagnostic ; aucune action sur l'équipement.
- Voix temps réel, compréhension d'images/vidéos et assistant agentique : en attente du choix de moteur (décision demandée le 10/12).
