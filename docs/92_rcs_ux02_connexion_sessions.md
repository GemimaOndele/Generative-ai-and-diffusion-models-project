# 92 — UX-02 : connexion et cycle de vie des sessions

| Champ | Valeur |
|---|---|
| Lot | UX-02 (refonte UX/UI, cahier de mission Omar : authentification, sessions) |
| Tickets Jira réutilisés | RCS-10 (qualité, sécurité, RGPD et validation), RCS-38 |
| Branche | `feat/omar-rcs-ux02-auth` (empilée sur UX-04, PR #76) |
| Données | Comptes synthétiques uniquement |

## 1. Problèmes constatés

| Priorité | Constat |
|---|---|
| P0 | Session de 30 min **sans avertissement** : à l'expiration, chaque panneau affichait « Session refusée » ou restait figé ; l'espace de travail restait affiché avec des données périmées. |
| P0 | Aucune prolongation possible : l'utilisateur perdait sa session en pleine saisie (critère WCAG 2.2.1 « Réglage du délai » non satisfait). |
| P1 | Mauvais mot de passe : message « Session refusée » en bas du panneau, loin du champ, sans focus ni état invalide. |
| P1 | Pas d'affichage du mot de passe, pas d'alerte de verrouillage des majuscules, bouton cliquable plusieurs fois pendant la connexion. |

## 2. Changements

### Serveur

- `POST /api/session/renew` : prolonge une session nommée **encore valide** de 30 min (glissant), avec un **plafond absolu de 8 h** (`SESSION_MAX_SECONDS`, une journée de travail). Réponses : 200 `{expires_in, max_lifetime_s}`, 401 `authentication_required` (session expirée ou révoquée), 403 `session_required` (jeton technique brut, non renouvelable), 405, 409 `session_max_lifetime` (moins d'une minute avant le plafond).
- Chaque prolongation est tracée (`renew`) dans le journal des sessions visible par l'administrateur, et persistée comme les autres mutations d'identité.
- Aucune modification des contrats existants (`/api/login`, `/api/session`, `/api/me`).

### Interface

- Le jeton reste **en mémoire uniquement** (jamais dans `localStorage`/`sessionStorage`) ; un rechargement de page demande une reconnexion (choix de sécurité conservé).
- Avertissement non bloquant 2 min avant l'expiration (compte à rebours, « Rester connecté » / « Se déconnecter », annoncé par `role="alert"` sans voler le focus).
- Expiration côté client **ou** réponse serveur `401 authentication_required` sur n'importe quel appel authentifié : retour à l'écran de connexion, données de l'espace effacées, message explicite « Votre session a expiré… les actions non confirmées n'ont pas été enregistrées », focus sur l'identifiant.
- Mauvais identifiants : alerte en ligne au-dessus du formulaire, `aria-invalid` + `aria-describedby` sur le mot de passe, champ vidé et focalisé. Le message ne distingue pas compte inconnu, suspendu ou mot de passe faux (pas de divulgation d'état de compte).
- Bouton « Afficher / Masquer » le mot de passe (`aria-pressed`, `aria-controls`), alerte « Verrouillage majuscules activé », bouton de connexion désactivé pendant la requête (« Connexion… »).
- FR/EN, thème sombre, mobile 360 px sans débordement.

## 3. Preuves

| Vérification | Résultat (local, 10/12/2026) | Nature |
|---|---|---|
| `tests/test_rcs_ux02_session.py` (prolongation glissante, expiration, plafond 8 h, jeton brut refusé, traçabilité, révocation) | 9 OK | mesuré |
| Suite pytest complète (hors test Streamlit, dépendance absente localement) | 536 OK, 6 ignorés | mesuré |
| `scripts/ux02_session_recipe.py` Chromium + axe-core 4.14.1 (écran de connexion et avertissement d'expiration) | PASS, 0 violation sérieuse/critique, 0 violation mineure sur la connexion | mesuré |
| Non-régression `demo_platform_browser`, `professional_navigation_recipe`, `ux01_dashboard_dossier_recipe`, `ux04_assignment_recipe`, `demo_platform_load` | PASS | mesuré |

`demo_platform_browser.py` : les trois vérifications « Session refusée » après un refus de connexion attendent désormais l'alerte en ligne « Identifiant ou mot de passe incorrect. » (même scénario, nouveau texte ; aucune vérification supprimée).

Captures : `01_connexion_erreur.png`, `02_avertissement_expiration.png`, `03_connexion_mobile.png` (artefact CI `rcs-ux02-recipe`).

## 4. Limites

- Le plafond de 8 h est suivi en mémoire du processus : après un redémarrage ou sur une autre instance, le plafond est recalculé à partir de l’expiration en cours, donc une session peut dépasser 8 h si le service redémarre. Un suivi persistant demanderait une colonne dans l'état d'identité (non fait sans accord sur le schéma).
- L'avertissement repose sur l'horloge du navigateur ; le serveur reste l'autorité (401).
- Plusieurs onglets ne se synchronisent pas entre eux (chaque onglet a son propre jeton en mémoire).
- Pas d'authentification multifacteur ni de SSO d'entreprise dans ce lot (fournisseurs Google/Microsoft existants inchangés).
- Données synthétiques ; pas de validation par des utilisateurs réels. Aucun déploiement Render effectué.
