# 90 — UX-01 : audit de l’application et lot « tableau de bord lisible, dossiers traçables »

Base : `origin/dev/governance-integration` @ `9446d8a` (10/12/2026). Données fictives et synthétiques uniquement.
Statut des affirmations : **vérifié** (commande ou capture locale), **hypothèse**, **proposition**.

## 1. Audit (lecture seule, local loopback)

### Architecture vérifiée
- Backend : serveur WSGI Python sans framework, `src/rcs/demo_api.py` (~100 Ko, routage par `if path == …`), contrôles d’accès serveur dans `access_policy.py` (`allowed()`, fail-closed), machine à états `demo_workflow.EDGES` (transitions humaines uniquement).
- Persistance : mémoire (`DemoWorkflow`), SQLite (`SQLiteDemoWorkflow`, journal `demo_event` append-only par triggers), PostgreSQL Neon (`PostgresDemoWorkflow`, requêtes fixes, rôle `rcs_runtime` en lecture + insert).
- Frontend : SPA HTML/CSS/JS sans build (`ui/demo_roles.html|js|css`, `equipment_ui.js`), ~150 Ko de JS, CSS en couches successives. i18n FR/EN par table `uiTranslations`.
- Authentification : sessions serveur expirantes (Bearer), PBKDF2-SHA256, rôles côté serveur ; aucun rôle accepté depuis le client (test existant). Mot de passe de démonstration public **réservé au loopback**.
- Tests : 70 fichiers pytest (483 PASS, 1 échec d’environnement `streamlit` absent, 7 skip — état initial vérifié), 3 recettes Chromium (`demo_platform_browser.py`, `professional_navigation_recipe.py`, `rcs_render_browser_recipe.py`).

### Problèmes UX/UI et métier constatés (vérifiés sur captures 1440 px et 390 px)
| Prio | Problème | Preuve / fichier | Traité ici |
|---|---|---|---|
| P0 | Tableau de bord administrateur : ~45 cartes KPI de même poids, mélangeant dossiers de démo, rejeu synthétique, scénario fictif, mesures HTTP et résultats de recherche (MIMII, yVent). Provenance seulement dans « ⓘ Détails ». Risque de confusion réel / simulé. | `showDashboard` dans `demo_roles.js` | **Oui** |
| P0 | Transitions de dossier exécutées en un clic (sauf clôture de premier niveau) : pas d’étape de validation humaine explicite. | boucle `task.actions` | **Oui** |
| P1 | Aucun historique de dossier visible, alors que le journal serveur existe (`demo_event`). | `task_view` | **Oui** |
| P1 | Écran périmé : un utilisateur pouvait agir sur un dossier déjà modifié par un autre sans être prévenu (erreur 403 générique). | `/api/advance` | **Oui** (409 `stale_state`) |
| P1 | Fraîcheur : « Actualisé le » = heure du navigateur, pas du calcul serveur. | `dashboard-freshness` | **Oui** |
| P1 | Graphiques entièrement à zéro dessinés comme des axes vides. | `dashboardChart` | **Oui** (état vide explicite) |
| P1 | Message d’action technique (`Action tracée : recorded / <uuid>`) loin du dossier concerné ; erreurs non localisées sur la carte. | `#status` | **Oui** (statut par carte + libellé métier) |
| P2 | En-tête mobile sur trois lignes, badge d’environnement redondant. | capture 390 px | Partiel (compactage CSS) |
| P2 | Radar / triangle sur des proportions de dossiers : faible valeur décisionnelle. | `renderDistribution` | Non (fonction conservée, à arbitrer) |
| P2 | `demo_api.py` et `demo_roles.js` monolithiques (> 100 Ko), CSS empilée par couches contradictoires. | tailles de fichiers | Non (refactorisation progressive proposée) |
| P2 | Pas d’assignation explicite d’un technicien nommé ni de statut « clôturé » distinct de `recorded`. | `EDGES` | Non (changement de modèle, à décider) |

Jira : aucun ticket UX dédié identifié (recherche JQL du 10/12) ; rattachement proposé RCS-38 (tableaux de bord) et RCS-30 (processus TO BE / transitions). **Proposition** : créer un ticket « UX-01 » pour ce lot.

## 2. Ce que ce lot change

### Backend (additif, rétrocompatible)
- `GET /api/tasks` : chaque dossier porte `history` (20 dernières transitions : `trace_id`, `action`, `before`, `after`, `role`, `timestamp_utc`). Aucune identité, photo, observation ni montant. La vue transverse administrateur ne l’expose pas.
- `POST /api/advance` : champ facultatif `expected_state`. S’il diffère de l’état courant → `409 {"error":"stale_state"}`, rien n’est écrit. Un rôle qui ne peut ni voir le dossier ni agir depuis l’état annoncé reçoit le refus habituel (pas d’indice sur l’état). Sans ce champ, comportement inchangé. **Limite assumée** : `expected_state` reste facultatif pour ne pas casser les anciens clients (`demo_platform_load.py`, scripts) ; le 409 ne protège donc que les requêtes qui le fournissent (l’interface l’envoie toujours). Contrat futur proposé : version d’API `v2` où `expected_state` est obligatoire sur `/api/advance`, l’ancien contrat étant retiré après migration des clients.
- `GET /api/dashboard` : `generated_at_utc` (heure de calcul serveur).
- **Changement de contrat (volontaire, validé par la demande du 10/12)** : `POST /api/advance` avec `action=submit` (devis fournisseur) exige désormais `quote_cents` ; sans montant → `400 {"error":"quote_amount_required"}`, rien n'est écrit. L'interface envoyait déjà toujours un montant ; seul un client API qui soumettait un devis vide est concerné. La couche métier (`advance`) reste inchangée pour les scripts internes.
- Aucun changement de schéma SQL : lecture de `demo_event` déjà autorisée (`GRANT SELECT`).

### Interface
- Tableau de bord groupé : **À traiter maintenant** (critiques, sans mesure, signaux manquants, réapprovisionnement, erreurs serveur, actions possibles — seulement si > 0), puis Dossiers, Parc · rejeu synthétique, Maintenance · scénario fictif, Stock · démonstration, Plateforme · mesures, Recherche · résultats versionnés (repliée par défaut). Chaque carte porte un badge de provenance (Démo / Rejeu synthétique / Scénario fictif / Mesuré / Estimation / Résultat versionné). Les cartes restent enfants directs de `#role-kpis` (compatibilité des recettes).
- Couleurs sémantiques : rouge critique, orange vigilance, **gris = absence de donnée, jamais « normal »**, bleu = décision à prendre ; contrastes clair/sombre.
- Dossiers : badge d’état, progression par étapes (maintenance 5 étapes ; remplacement/achat 8 étapes), historique chronologique, **confirmation en deux temps** pour toute transition (« Décision humaine… ne commande aucun équipement »), statut par carte, gestion 409 avec rechargement, message d’erreur métier (jamais de faux succès : l’interface n’affiche « Action tracée » qu’après réponse 200 du serveur).
- Fraîcheur : heure de calcul serveur affichée ; en cas d’échec d’actualisation, les anciens chiffres sont marqués « conservés (calculés à HH:MM) ».
- Devis : montant validé (0,01 € à 1 000 000 €, deux décimales, virgule acceptée), **figé** (lecture seule) pendant la confirmation et affiché en euros dans le panneau ; Échap ou Annuler le rend modifiable ; le montant envoyé est celui affiché.
- FR/EN : libellés, notes de provenance, titres et légendes des graphiques du tableau de bord, groupes, badges, cartes de dossier, actions, historique, confirmations et messages d'erreur traduits ; changement de langue appliqué aussi aux dossiers. Les empreintes SHA-256 des notes de recherche sont conservées telles quelles.
- Accessibilité : audit axe-core 4.14.1 (règles WCAG 2.0 à 2.2 A/AA) intégré à la recette ; corrections : nom accessible des « ⓘ Détails » (critère 2.5.3), boutons Précédent/Suivant, contraste du libellé NAVIGATION en thème sombre ; boutons de groupe avec `aria-expanded` et nom explicite ; panneau de confirmation focalisé, fermeture par Échap ; progression avec `role="img"` et libellé.

## 3. Tests réellement exécutés (local, 10/12/2026)
| Commande | Résultat |
|---|---|
| `PYTHONPATH=src python -m pytest -q` | 510 PASS, 1 FAIL préexistant (`streamlit` non installé, inchangé), 7 skip |
| `pytest tests/test_rcs_ux01_dossier_history.py` | 27 PASS (mémoire, SQLite, API) ; `test_rcs_demo_api` couvre le devis sans montant (400) |
| `python scripts/rcs_postgres_recipe.py` puis `python scripts/rcs_postgres_ux01_recipe.py` (PostgreSQL 16 local, rôle `rcs_runtime`, schémas v1 à v8 comme en CI) | PASS / PASS (2 tests : historique, 409 y compris en concurrence, audit non modifiable, devis sans montant refusé, montant stocké exact, `generated_at_utc`) |
| `python scripts/ux01_dashboard_dossier_recipe.py` (Chromium + axe-core 4.14.1) | PASS : badges sur 100 % des cartes, repli, 2 états vides, 0 débordement à 360/768/1440 px, Annuler n'écrit rien, 409 sans écriture, devis 499,50 € figé puis stocké 49950 centimes, interface EN, **0 violation axe sérieuse/critique** (tableau de bord clair et sombre, dossiers) |
| `python scripts/demo_platform_browser.py`, `professional_navigation_recipe.py`, `demo_platform_load.py` | PASS (recettes adaptées au clic « Confirmer » et au champ `history`, aucune assertion retirée) |
| `rcs_render_browser_recipe.py` (Render) | ND : nécessite l'hôte Render ; aucun déploiement dans ce lot |

## 4. Limites et suite proposée
- Pas de validation humaine indépendante de l’ergonomie ni de test avec lecteur d'écran ; axe-core ne couvre qu'une partie des critères WCAG (environ un tiers détectable automatiquement).
- L'audit axe porte sur le tableau de bord et les dossiers ; les autres écrans (connexion, Lia, données) seront audités dans leurs lots.
- Non traité (lots suivants proposés) : UX-02 parcours d’authentification et en-tête ; UX-03 fiche équipement et monitoring (filtres, périodes, historique d’anomalies) ; UX-04 assignation nominative et clôture explicite des interventions (changement de modèle à valider) ; UX-05 découpage progressif de `demo_roles.js` / `demo_api.py` ; Lia (prompts 03–05 du cahier de mission).
- Rollback : revert des deux commits ; aucune migration, aucune donnée à restaurer.

## Lecture bornée de l'historique (revues du 12/12/2026)

`task_view` ne lit l'historique que des dossiers visibles par le principal (même règle que la liste : action autorisée depuis l'état courant ou droit `view`), et pour chacun seulement ses `HISTORY_LIMIT` (20) derniers événements via l'index `(resource_id, timestamp_utc, trace_id)`. SQLite crée l'index au démarrage ; PostgreSQL l'obtient par `sql/rcs_demo_postgres_v8_1_event_index.sql` (index seul, **non appliqué sur la base hébergée** : décision d'équipe ; sans lui le résultat reste correct, seule la lecture est plus lente sur un gros journal). Test : 600 événements anciens, plan SQLite indexé, dossier hors périmètre jamais lu.


## Contrôles de changement de périmètre — 12/12/2026

Deux scénarios de régression sont ajoutés au mixin exécuté en mémoire et SQLite : passage incident → intervention (retrait des dossiers pour les rôles cliniques, maintien du technicien et responsable) ; parcours remplacement → devis → achat (fournisseur assigné seulement, refus des autres fournisseurs, organisation/service différents et compte inactif). Ils vérifient la révocation de la visibilité du dossier entier, donc de son historique, pour les rôles qui n'ont plus ou n'ont jamais eu accès. Ils ne modifient pas les droits existants. La visibilité des événements des étapes antérieures pour un rôle nouvellement autorisé, notamment le fournisseur ou la finance, reste une décision métier d'Aminata à enregistrer, puis à tester spécifiquement. Aucune recette distante ni validation métier n'est déduite.

## Historique après changement de périmètre — décision du 15/12/2026

Décision métier d'Aminata, consignée sur la PR #75 le 15/12/2026 : le journal d'audit reste complet ; un rôle qui perd l'accès au dossier perd aussi son historique ; un rôle nouvellement autorisé ne lit que les événements à partir de celui qui fait entrer le dossier dans son périmètre ; les événements antérieurs restent réservés aux rôles toujours habilités. Cette décision n'est pas une approbation technique de la PR.

Mise en œuvre côté serveur (`scoped_history` dans `src/rcs/demo_workflow.py`, utilisée par les stockages mémoire, SQLite et PostgreSQL) : un événement est montré à un rôle si le dossier, dans le type et l'état juste avant ou juste après cet événement, était visible par ce rôle (même règle que la liste des dossiers). Le type de chaque étape est reconstruit à rebours depuis le type courant, ce qui reste compatible avec la lecture bornée aux `HISTORY_LIMIT` derniers événements. Aucune donnée n'est effacée ni réécrite : le filtrage est fait à la lecture.

Résultat calculé sur le parcours incident → intervention → remplacement → devis (tests) :

| Rôle | Premier événement visible | Événements cachés |
| --- | --- | --- |
| Achats | `recommend_replacement` (entrée du dossier dans son périmètre) | `report`, `qualify`, `validate` |
| Finance | `propose` | `report`, `qualify`, `validate`, `recommend_replacement` |
| Fournisseur assigné | `request_quote` | toutes les étapes de remplacement antérieures |
| Responsable biomédical (ticket créé) | `triage` | `create` (file de premier niveau) |

Preuves : `test_newly_authorized_roles_never_see_earlier_internal_events` (mémoire et SQLite, parcours remplacement → devis → achat, aucune action ni trace_id antérieure exposée), assertion fournisseur ajoutée à `test_supplier_scope_changes_only_for_assigned_supplier`, et recette PostgreSQL 16 locale `scripts/rcs_postgres_ux01_recipe.py` (fournisseur via l'API : `request_quote`, `submit`). Limites : comme les événements masqués occupent la fenêtre des 20 derniers, un rôle peut voir moins de 20 lignes ; pas de recette sur la base hébergée.
