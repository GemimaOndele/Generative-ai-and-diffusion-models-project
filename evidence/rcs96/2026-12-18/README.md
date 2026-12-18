# RCS-96 — recette navigateur des pièces jointes (18/12/2026)

Script : `scripts/rcs96_attachment_recipe.py` sur `main` c2f8578 (fusion #97).
Exécution : conteneur Linux, Chromium 158 headless, application locale en loopback
(`127.0.0.1:8765`, base SQLite temporaire, compte de démonstration technicien).
Résultat : **40/40 contrôles réussis** (20 desktop 1280×900, 20 mobile 390×844). Détail dans `report.json`.

Contrôlé : sélecteur sans PDF/DOCX ; .txt UTF-8 accepté ; insertion d'extrait seulement après
confirmation, marquée « contenu non fiable », bornée à 1 800 caractères ; refus de la boîte de dialogue
sans effet ; refus d'un .pdf, d'un PDF renommé .txt, d'un DOCX (ZIP) renommé .md, d'un .log binaire,
d'un fichier vide et d'un fichier > 10 Mio ; limite de 4 fichiers ; retrait d'un fichier ;
image acceptée sans analyse automatique ; aucune requête hors origine ni contenu de fichier dans une requête.

Limites : fichiers synthétiques uniquement ; navigateur émulé (pas d'appareil mobile réel, ni Safari/Firefox) ;
environnement local, pas Azure ni Render ; OCR, vision et vidéo non exécutés (boutons seulement) ;
pas d'extraction PDF/DOCX (formats retirés, option prévue par le critère d'acceptation).
Aucune donnée patient.
