# 98 — Refonte UX/UI de RoboCare Sentinel (identité, accueil, connexion, espaces métiers)

Jira : RCS-43 (refonte UX/UI), RCS-10 (authentification). Branche : `dev/data-benchmark`
(branche permanente d'Omar, qui consolide #75 → #80, #83, #18, #25, #50, #51, #52, #66).
Point de départ : commit `590109a` de la PR #83, comme demandé par le cahier de refonte.

## 1. Identité visuelle

| Élément | Choix |
|---|---|
| Couleurs | primaire `#163B45`, accent `#287C78`, fond `#F5F7F9`, surface `#FFFFFF`, texte `#25313B` (moodboard) |
| Typographie | Inter variable 5.3.2 auto-hébergée (`/brand/inter.woff2`, SIL OFL, SHA-256 vérifié au démarrage), repli Roboto / système |
| Logo | marque originale : trois tuiles dont l'espace vide forme une croix, pastille d'accent (capteur). `src/rcs/ui/brand/` (couleur, inverse, monochrome, logo complet) |
| Styles | `src/rcs/ui/rcs_brand.css` chargé après l'ancien CSS ; aucun dégradé, aucune `@keyframes` (vérifié par test) |
| Icônes PWA | `icon-192.png`, `icon-512.png`, manifeste `theme_color #163B45` |

La CSP stricte est conservée ; seule la directive `font-src 'self'` est ajoutée.

## 2. Accueil public

- Supprimés : vidéo de fond, « Pause vidéo », « Scène suivante », contrôle du son.
- En-tête réel (logo, Solution, Fonctionnalités, Métiers, Assistance, « Se connecter »), menu mobile, pied de page
  (aide, confidentialité, mentions légales académiques, crédits photo).
- Photos déjà présentes et sous licence (`media/ATTRIBUTION.md`) : échographe SIM-003 (CC BY 2.0),
  IRM SIM-004 (CC BY-SA 4.0, affichée en faible opacité car un logo constructeur est visible). Crédits affichés.

## 3. Connexion unifiée

- Un seul formulaire : « Adresse e-mail ou nom d'utilisateur » + mot de passe. Le formulaire séparé
  « Comptes de test » et la liste déroulante des 9 profils sont supprimés ; aucun mot de passe de démonstration
  n'apparaît dans la page.
- Le rôle est déterminé par le serveur à partir du compte (aucun choix de rôle côté client).
- Les 9 comptes de démonstration ont une adresse sur le domaine réservé `demo.robocare.test`
  (RFC 2606, non routable) : on n'invente pas d'adresse réelle, comme l'exige le cahier.
- Un nom ou un prénom n'est jamais un identifiant de connexion (règle du cahier).
- Message d'erreur neutre « Identifiant ou mot de passe incorrect. » ; identifiant ≤ 254 caractères,
  mot de passe ≤ 128 ; identifiant invalide → 400.
- Inscription, vérification, récupération et réinitialisation par e-mail (si le fournisseur géré est configuré),
  demande de compte et invitation restent disponibles, regroupées derrière « Créer un compte » / « Mot de passe oublié ? ».
- Prénom et nom : affichés dans le profil (`GET /api/profile/account`) et modifiables via
  `POST /api/profile/identity` pour les comptes à mot de passe de l'organisation DEMO.

**Limite :** prénom et nom sont gardés en mémoire jusqu'au redémarrage (`"persistence":"memory_until_restart"`).
Une colonne PostgreSQL demanderait une migration distante, exclue par le cahier ; c'est une décision d'équipe.

## 4. Espaces des 9 métiers

- Navigation regroupée : « Mon activité » (tableau de bord, dossiers et interventions, planning, équipements,
  stock et achats, messages, RoboCare AI), « Espace technique » (données et modèles, observabilité,
  administration), « Compte » (ma session). Les entrées restent filtrées par les permissions existantes.
- Tableau de bord en trois vues : « Priorités » (défaut : actions principales du métier + indicateurs prioritaires),
  « Tous les indicateurs », « Analyses graphiques ».
- « Actions principales » ordonnées par importance métier pour chaque rôle, uniquement si la permission existe.
- Mobile (≤ 600 px) : barre d'onglets en bas, en-tête compact. Tablette (≤ 1024 px) : grilles réduites.

## 5. RoboCare AI

Barre de titre avec « Fermer », suggestions en puces, zone de saisie avec outils (joindre, caméra, micro, voix,
écoute, interruption), réglages vocaux et étude regroupés en pied de panneau. Fonctions inchangées
(OCR, voix et vision sur l'appareil, repli serveur).

## 6. Fonctions conservées

Authentification, permissions, données, supervision, maintenance prédictive, planning, QR, interventions,
stock, achats, Stripe (mode test), traçabilité, historique confidentiel par périmètre, modèles d'IA.
Aucune route supprimée, aucune règle d'autorisation assouplie, aucun test neutralisé : deux tests qui encodaient
l'ancienne exigence (liste de comptes de démonstration visible) ont été remplacés par l'exigence inverse.

## 7. Preuves

- `tests/test_rcs_refonte_ui.py` (6 tests) : 9 comptes par identifiant et par e-mail, erreurs neutres,
  profil, demande de compte, ressources de marque et CSP, absence de vidéo, de mot de passe, de dégradé.
- Pytest complet : 627 réussis (hors test Streamlit, dépendance absente en local).
- Recettes Chromium adaptées au nouveau parcours (`#open-login`) et réussies : UX-01, UX-02, UX-03, UX-04,
  planning, navigation professionnelle, démo plateforme, Render, Lia OCR, Lia voix/vision.
- Captures avant/après : `robocare/refonte/avant|apres/` dans les fichiers du projet.

## 8. Points ouverts

- La PR #85 (système de design React + Vite) recouvre une partie de cette refonte : à arbitrer en équipe.
- Déploiement Render : seulement après validation (non effectué).
