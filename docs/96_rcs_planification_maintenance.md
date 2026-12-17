# 96 — Planification de maintenance : vues semaine, jour, mois et liste

| Champ | Valeur |
|---|---|
| Lot | Planification (refonte préproduction SaaS, cahier de mission Omar ; retour d'équipe du 12/12/2026 avec maquette « Planning de maintenance ») |
| Ticket Jira réutilisé | RCS-44 (parcours technicien) |
| Branche | `feat/omar-rcs-planning` (empilée sur la PR #80, Lia voix et vision) |
| Données | **Exemple fictif** : plan hebdomadaire synthétique calculé + décisions humaines de démonstration. Aucune donnée patient, aucune télémétrie hospitalière |
| Migration | `sql/rcs_demo_postgres_v10_planning.sql` (**non appliquée** sur la base hébergée : décision d'équipe) |

## 1. Besoin

La maquette fournie par l'équipe montre un planning hebdomadaire par créneaux (contrôles quotidiens à 8 h, maintenances à 10 h et 14 h) avec une légende de couleurs : contrôle (bleu), préventif (vert), prédictif (orange), correctif (rouge), stock (violet). L'application n'avait aucune vue calendaire : les interventions n'existaient que sous forme de dossiers.

## 2. Modèle

- **Plan fictif calculé, jamais stocké** : 14 créneaux par semaine (`maintenance_planning.TEMPLATE`), identifiants déterministes `PLAN-AAAAWss-NN`. Deux créneaux sont volontairement non assignés (prédictif respirateur, correctif pompe) pour exercer l'assignation.
- **Décisions humaines en journal append-only** (`demo_planning_event`) : `create`, `reschedule`, `assign`, `start`, `complete`, `cancel`. L'état d'un créneau est le repli de ses événements : l'historique complet est conservé par construction (versions, ancien horaire, technicien, motif).
- Heures locales du site de démonstration (Europe/Paris), quarts d'heure, plage 07:00–20:00, horizon −30 jours / +1 an, durée 15 min à 8 h.
- **Aucune action automatique sur un équipement** : `start` et `complete` ne font que tracer le travail humain (`automatic_equipment_action: false` dans l'API).

## 3. Droits (serveur, fail-closed)

| Rôle | Voit | Peut faire |
|---|---|---|
| Responsable biomédical | tout | créer, déplacer, assigner/réassigner, annuler (motif obligatoire) |
| Technicien biomédical | tout | démarrer **puis** terminer **ses** créneaux (terminer exige un démarrage préalable ; compte rendu ≤ 300 caractères) |
| Administrateur IT | tout | consultation |
| Médecin, manipulateur | créneaux de Radiologie | consultation, sans nom de technicien ni historique |
| Sage-femme | Maternité, Néonatologie | consultation, sans nom de technicien ni historique |
| Achats | créneaux « stock » | consultation |
| Finance, fournisseur | — | 403, entrée de menu masquée |

Refus systématiques : double réservation d'un même technicien ou d'un même équipement (409 `planning_conflict` avec la liste des créneaux en conflit), version périmée (409 `stale_state`, rien n'est écrit), clé JSON inattendue (400), identité interne jamais exposée (poignée SHA-256 comme pour UX-04).

## 4. API

| Route | Réponse |
|---|---|
| `GET /api/planning/<AAAA-MM-JJ>/<jours 1..42>` | `{start, days, today, timezone, slots[], kinds, equipment, can_create, technicians (responsable seulement), scope, automatic_equipment_action}` ; 503 `planning_unavailable` sans migration v10 |
| `POST /api/planning` | `{action, slot_id?, expected_version?, kind?, equipment_id?, title?, start?, minutes?, technician?, note?, reason?}` → 200 `{slot, event_id}` ; 400 / 403 / 404 / 409 / 503 |

## 5. Interface (`src/rcs/ui/planning_ui.js`)

- Entrée « Planning » dans la navigation (et raccourci du tableau de bord) pour les rôles autorisés.
- Vues **Semaine** (lun.–ven., week-end affiché seulement s'il porte un créneau), **Jour**, **Mois** (6 semaines, 3 créneaux par jour puis « +n autres ») et **Liste** (tableau accessible). Sur mobile (≤ 700 px), la liste est la vue par défaut.
- Légende-filtres cliquables par type (avec compteurs), filtre technicien (tous, non assignés, mes interventions, par nom pour le responsable) et filtre équipement.
- Fiche créneau : faits, actions autorisées par le serveur, **confirmation en deux étapes**, message de conflit explicite, historique horodaté.
- Formulaire de création (responsable). FR/EN, thème sombre, contrastes WCAG AA, cibles ≥ 24 px.

## 6. Preuves (mesurées le 12/12/2026, conteneur de développement)

| Vérification | Résultat |
|---|---|
| `tests/test_rcs_planning.py` (règles, mémoire, SQLite append-only, API) | 10/10 |
| Suite complète `pytest` | 560 réussis, 7 ignorés, 1 échec préexistant lié à l'environnement (`streamlit` absent, `test_rcs52_dashboard`) |
| `scripts/planning_recipe.py` (Chromium, 6 comptes) | PASS : 14 créneaux et 5 types, filtres, assignation, double réservation refusée puis déplacement, création, version périmée refusée, technicien démarre/termine, périmètres médecin/achats/finance, anglais, 360 px sans débordement, **0 violation axe grave ou critique**, **0 erreur de page ou CSP** |
| `scripts/rcs_postgres_planning_recipe.py` sur PostgreSQL 16 local, rôle restreint | sans v10 : 503 `planning_unavailable`, dossiers intacts ; avec v10 : cycle complet, conflit, version périmée, piste non modifiable (UPDATE/DELETE refusés), décisions concurrentes sérialisées |
| Non-régression navigateur | recettes UX-01, UX-02, UX-03, UX-04, OCR Lia, plateforme démo, navigation professionnelle : PASS |

Captures : `artifacts/planning/` (CI, artefact `rcs-planning-recipe`).

## 7. Limites

- Plan et décisions **fictifs** ; aucune connexion à une GMAO réelle, aucun calcul de charge ni d'optimisation automatique.
- Pas de glisser-déposer : le déplacement passe par la fiche (accessible au clavier). Récurrences personnalisées non gérées (seul le plan type est récurrent).
- La migration v10 doit être appliquée par l'équipe sur la base hébergée ; d'ici là le module affiche un message clair et le reste de l'application fonctionne.
- Validation UX humaine indépendante à faire ; ces recettes automatisées ne la remplacent pas.

## 8. Retours de Gémima du 12/12 : synchronisation, IA, disponibilités, mobile

| Demande | Ce qui est fait | Où |
|---|---|---|
| Synchronisation avec alertes, anomalies et prédictions | Chaque équipement visible est évalué sur le dernier point du rejeu synthétique et la prévision `linear_prefix_baseline` (+2 points) déjà affichées dans le parc. Si un créneau existant du bon type couvre déjà le signal dans l'horizon, aucune proposition n'est faite et le lien vers ce créneau est affiché (« signal déjà couvert »). | `maintenance_planning.proposals`, `COVERS` |
| Propositions IA avec validation humaine | Règles : alerte rouge → correctif 90 min sous 1 jour ouvré ; signal absent → contrôle 30 min sous 1 jour ; orange ou prévision rouge → prédictif 60 min sous 3 jours ; prévision orange → préventif 60 min sous 5 jours. Créneau libre le plus tôt (technicien le moins chargé, équipement libre, indisponibilités respectées), sans chevauchement entre propositions. **Calculées, jamais stockées** : seul le responsable biomédical valide (événement `create`, origine `ai_accepted`, fondement conservé) ou écarte avec un motif (`dismiss_proposal`). Le serveur recalcule la proposition à la validation ; une proposition périmée renvoie 409 `proposal_unavailable`. `clinical_failure_probability` vaut toujours `null`. | `decide`, API `POST /api/planning` |
| Disponibilités techniciens, dossiers, stocks | Indisponibilités (`absence`, identifiants `ABS-*`) déclarées par le responsable ou par le technicien pour lui-même ; elles bloquent les réservations (conflit `absence`) et ne sont visibles que du responsable, de l'administrateur et du technicien concerné. Tableau de charge par technicien (planifié, indisponible, capacité ouvrée). Lien facultatif vers un dossier d'intervention visible par le responsable. Pièces du stock fictif de la même famille affichées avec quantité et seuil. | `visible_slot`, `availability`, `dossier_id`, `parts` |
| Rappels et retards | Rappel 24 h avant ; « non démarrée à l'heure » ; « en retard » si en cours après l'heure de fin. Un créneau du plan fictif jamais touché ne reçoit que le rappel. Les alertes apparaissent dans le planning (« À surveiller ») et dans le centre de notifications ; RoboCare AI propose l'action « Planning ». | `alerts`, `notification_center` |
| Conflits et indisponibilités | Même technicien, même équipement, ou technicien indisponible : refus 409 `planning_conflict` avec la liste des créneaux en cause. | `conflicts` |
| Persistance après déconnexion | Testé : nouvelle session et redémarrage sur la même base SQLite ; recette navigateur : déconnexion, reconnexion, indisponibilité toujours présente ; PostgreSQL : décisions relues par un nouveau dépôt. | tests, recettes |
| Mobile | Bouton RoboCare AI réduit à une icône ronde de 48 px au-dessus de la barre de navigation (nom accessible conservé) ; les pages réservent la place des deux ; l'onglet actif de la barre est ramené à l'écran. Vérifié à 360 px : bas de page jamais masqué. | `demo_roles.css`, `equipment_ui.js` |
| Permissions par profil | Lecture des propositions : administrateur, responsable, technicien. Décision : responsable seul. Profils cliniques, achats : ni propositions ni disponibilités. Finance, fournisseur : pas de planning. Testé pour les 9 profils. | `can_see_proposals`, `can_create` |
| Distinction démo / IA / enregistré | Motif hachuré = démo fictive ; bordure pleine = enregistrée ; pointillés + badge « IA · à valider » = proposition ; badge « IA · validée » = proposition validée ; gris hachuré = indisponibilité. Légende affichée, colonne « Origine » en vue liste, origine détaillée dans chaque fiche. | `planning_ui.js` |

La migration `sql/rcs_demo_postgres_v10_planning.sql` (non appliquée sur la base hébergée) accepte désormais les actions `absence` et `dismiss_proposal` et les identifiants `ABS-*` et `AIP-*`.

Preuves du 12/12 (conteneur de développement, serveur local, données fictives) : `tests/test_rcs_planning.py` 18/18 ; suite `pytest` 577 réussis, 6 ignorés (hors `test_rcs52_dashboard`, `streamlit` absent) ; `scripts/planning_recipe.py` PASS avec validation et rejet de propositions, indisponibilité puis déconnexion et reconnexion, 360 px, 0 violation axe grave ou critique, 0 erreur de page ou CSP ; `scripts/rcs_postgres_planning_recipe.py` OK avec et sans v10 ; recettes navigation professionnelle et plateforme démo PASS.

**Limites.** Les « prédictions » sont l'indice de démonstration du rejeu synthétique, pas un modèle entraîné ni une probabilité de panne. Pas de notification hors application (courriel, SMS). Rien de tout cela n'est vérifié sur l'application hébergée tant que la migration v10 n'est pas appliquée et que Render n'est pas redéployé (décisions d'équipe).

## 9. Recette ciblée — gestion des créneaux par le responsable (14/12/2026)

Le responsable biomédical peut créer un créneau, l'assigner, retirer l'affectation en sélectionnant « Non assigné », le réassigner et l'annuler avec un motif. L'annulation est logique : l'état devient `cancelled`, l'historique reste consultable, aucune suppression physique. Un technicien désassigné ne peut pas démarrer le créneau. Le test HTTP complémentaire vérifie ces opérations, les refus d'écriture pour les autres rôles et le motif obligatoire, sans modifier la règle métier existante. CI et recette humaine du nouveau HEAD restent à confirmer. Les changements sur un créneau déjà en cours (réassignation, déplacement, annulation) nécessitent encore un arbitrage métier explicite ; ils ne sont pas modifiés par ce test.
