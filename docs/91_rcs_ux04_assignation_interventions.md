# 91 — UX-04 : assignation nominative, suivi, réassignation et clôture des interventions

| Champ | Valeur |
|---|---|
| Lot | UX-04 (refonte UX/UI, cahier de mission Omar, prompt 07 parcours métier et RBAC) |
| Tickets Jira réutilisés | RCS-30 (TO BE / transitions), RCS-38 (tableaux de bord) |
| Branche | `feat/omar-rcs-ux04-interventions` (empilée sur UX-01, PR #75) |
| Décision métier | Principe validé par Gémima le 10/12/2026 : assignation nominative, suivi, réassignation, clôture après validation humaine |
| Données | Synthétiques uniquement (comptes et dossiers de démonstration) |

## 1. Problème constaté (audit UX-01)

- Un dossier « Transmis au technicien » était visible et actionnable par **tous** les techniciens : aucun responsable nommé, risque de double intervention ou d'intervention oubliée.
- Une intervention « consignée » était l'état final : aucune revue du responsable, aucune clôture explicite, aucune possibilité de réouverture.
- Le technicien n'avait aucun moyen de filtrer « mes dossiers ».

## 2. Règles métier implémentées (serveur, fail-closed)

| Règle | Où |
|---|---|
| Seul le **responsable biomédical** assigne ou réassigne (`assign`) un incident `reported`/`qualified` ou une intervention `technically_validated` | `access_policy.py` (ROLE_ACTIONS + STATE_RULES), `check_assign()` |
| Une fois un dossier assigné, seules les actions techniques `qualify`, `record`, `recommend_replacement` du **technicien assigné** sont autorisées ; les autres techniciens voient le dossier sans bouton | `assignee_blocks()` appliqué dans `advance()` et `task_view()` |
| Dossier non assigné : comportement historique conservé (tout technicien du service peut agir) | idem, aucune régression des parcours existants |
| Réassignation au même technicien refusée (`already_assigned`) ; assignation sur état périmé → 409 `stale_state` | `check_assign()`, `check_expected_state()` |
| L'incident validé devient l'intervention et **conserve son technicien** | ressource unique, table d'assignation par `resource_id` |
| Clôture `recorded → closed` et réouverture `recorded → technically_validated` réservées au responsable (validation humaine) | `EDGES`, `access_policy.py` |
| Chaque (ré)assignation est un événement `demo_event` (`assign` / `reassign`, état inchangé) + une ligne `demo_assignment` **append-only** | SQLite : triggers ; PostgreSQL : `GRANT SELECT, INSERT` seulement au rôle `rcs_runtime` |

Aucune commande d'équipement n'est déclenchée ; la décision humaine reste finale.

## 3. API

| Route | Rôle | Réponse |
|---|---|---|
| `GET /api/technicians` | responsable | `{"technicians":[{"id":<poignée opaque SHA-256>, "name":<nom affiché>}]}` ; aucune identité interne exposée |
| `POST /api/assign` `{resource_id, technician, expected_state?}` | responsable | 200 `{event, assignee}` ; 400 `invalid_request` / `invalid_assignee` / `already_assigned` ; 403 `operation_denied` ; 409 `stale_state` ; 503 `assignment_unavailable` |
| `GET /api/tasks`, `/api/dashboard` | tous | champ `assignee: {name, is_me}` (omis si non assigné) ; historique avec nom du technicien pour les lignes d'assignation |
| Tableau de bord | technicien : `assigned_to_me` ; responsable : `unassigned_open`, `awaiting_closure` | source `workflow_demo` |

Compatibilité : contrat inchangé pour les dossiers non assignés (`demo_platform_load.py` inchangé). Nouveaux libellés d'actions : `close`, `reopen`, `assign` (non listé dans les boutons génériques).

## 4. Interface

- Ligne « Technicien assigné : nom (vous) » sur chaque dossier.
- Contrôle d'assignation (liste des techniciens + confirmation en deux temps, même panneau que UX-01).
- Filtre technicien « Toutes / Assignées à moi ».
- Badges « Intervention consignée » / « Intervention clôturée » ; étape 6/6 « Dossier clôturé ».
- Historique : « Assignation → nom », « Réassignation → nom ».
- Libellés FR/EN.

Captures (données synthétiques) : `01_dossier_cloture_historique.png`, `02_technicien_mobile.png` (artefact CI `rcs-ux04-recipe`).

## 5. Base de données

- Nouvelle migration `sql/rcs_demo_postgres_v9_assignment.sql` : table `rcs_demo.demo_assignment` (FK vers `demo_event` et `demo_resource`), index, `GRANT SELECT, INSERT` au rôle runtime.
- **Tant que la migration n'est pas appliquée**, l'application ne casse pas : `to_regclass` détecte l'absence de la table, le bouton d'assignation n'apparaît pas et `POST /api/assign` répond 503 `assignment_unavailable` (vérifié en CI avant migration).
- **Aucune migration distante n'a été appliquée.** L'application sur la base hébergée (Neon / Render) demande l'accord de l'équipe.

## 6. Preuves et tests

| Vérification | Résultat (local, 10/12/2026) | Nature |
|---|---|---|
| `tests/test_rcs_ux04_assignment.py` (mémoire + SQLite + API) | 17 tests OK | mesuré |
| Suite pytest complète (hors test Streamlit, dépendance absente de l'environnement) | 527 OK, 6 ignorés | mesuré |
| `scripts/rcs_postgres_ux04_recipe.py` sur PostgreSQL 16 local, rôle restreint | sans v9 : repli 503 OK ; avec v9 : cycle complet, concurrence sérialisée, trace non modifiable OK | mesuré |
| `rcs_postgres_recipe.py`, `rcs_postgres_ux01_recipe.py` après v9 | OK | mesuré |
| `scripts/ux04_assignment_recipe.py` (Chromium, 2 techniciens, invitation admin, assignation, réassignation, clôture, axe-core 4.14.1) | PASS, 0 violation sérieuse/critique | mesuré |
| Non-régression navigateur : `demo_platform_browser`, `professional_navigation_recipe`, `ux01_dashboard_dossier_recipe`, `demo_platform_load` | PASS | mesuré |

CI : étapes ajoutées à `tp09-visual.yml` et `rcs-postgres-integration.yml`.

## 7. Limites

- Données et comptes synthétiques ; aucune validation par des utilisateurs réels.
- Pas de notification (e-mail, push) au technicien assigné : visible uniquement dans l'application.
- Pas de charge de travail ni de disponibilité des techniciens (planning) ; prévu pour un lot ultérieur si validé.
- Annuaire des techniciens dérivé des comptes existants (base + invités actifs), pas d'un référentiel RH.
- Déploiement Render et migration v9 distante : non faits, décision de l'équipe.
