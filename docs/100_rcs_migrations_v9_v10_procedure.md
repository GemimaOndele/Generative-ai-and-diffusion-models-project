# 100 — Migrations PostgreSQL v9/v10 : procédure, sauvegarde, restauration et recette

Jira : RCS-30 (v9, assignation nominative), RCS-44 (v10, planification). À préparer avec Ayoub
(intégration, persistance, retour arrière). **Rien n'a été appliqué sur la base hébergée (Neon/Render).**
L'exécution demande l'accord explicite d'Omar et de l'équipe, après validation du candidat #86.

## 1. Ce que font les deux migrations

| Fichier | Crée | Droits du rôle `rcs_runtime` | Sans la migration |
|---|---|---|---|
| `sql/rcs_demo_postgres_v9_assignment.sql` | table `rcs_demo.demo_assignment` + index | `SELECT, INSERT` seulement (journal non modifiable) | API d'assignation en `503 assignment_unavailable`, le reste fonctionne |
| `sql/rcs_demo_postgres_v10_planning.sql` | table `rcs_demo.demo_planning_event` + index + séquence | `SELECT, INSERT`, `USAGE` sur la séquence | API de planning en `503 planning_unavailable`, le reste fonctionne |

Les deux fichiers sont transactionnels (`BEGIN … COMMIT`) et idempotents (`IF NOT EXISTS`). Ils ne modifient
ni ne suppriment aucune donnée existante : ils ajoutent seulement des tables.

## 2. Outil de contrôle en lecture seule

`scripts/rcs_pg_migration_preflight.py` ouvre une session **en lecture seule**. Pour chaque fichier `sql/rcs_demo_postgres_v*.sql`, il vérifie :
- la présence des tables, colonnes et index créés ;
- les droits accordés à `rcs_runtime` ;
- le nombre de lignes de chaque table `rcs_demo`.

La chaîne de connexion est lue uniquement dans `RCS_PREFLIGHT_DSN`, jamais en argument : elle n'apparaît donc ni dans l'historique du shell ni dans les journaux de CI.

```bash
export RCS_PREFLIGHT_DSN='…'                       # propriétaire du schéma, jamais committé
python scripts/rcs_pg_migration_preflight.py --json avant.json          # état + comptes
python scripts/rcs_pg_migration_preflight.py --expect-applied 8.1       # code 1 si v1…v8.1 manque
python scripts/rcs_pg_migration_preflight.py --compare avant.json apres.json  # code 1 si une table perd des lignes
```

## 3. Procédure proposée (à valider avec Ayoub)

1. **Gel** : annoncer la fenêtre de maintenance et arrêter les écritures de démonstration. Relever le SHA déployé.
2. **État initial** : lancer le contrôle avec `--expect-applied 8.1`. Si v1 à v8.1 ne sont pas toutes présentes, s'arrêter et analyser l'écart.
3. **Sauvegarde** : `pg_dump -Fc -f robocare_AAAAMMJJ.dump <base>`, puis `--json avant.json` **immédiatement après** le dump. La sauvegarde est conservée hors dépôt.
4. **Test de restauration avant migration** : restaurer le dump dans une base jetable (`createdb … && pg_restore -d … --exit-on-error`), lancer le contrôle sur cette base, puis `--compare avant.json restaure.json`. Le résultat doit être PASS.
5. **Migration** : `psql -v ON_ERROR_STOP=1 -f sql/rcs_demo_postgres_v9_assignment.sql`, puis la même commande avec v10.
6. **Contrôle après** : `--expect-applied 10 --json apres.json`, puis `--compare avant.json apres.json`. Le résultat doit être PASS.
7. **Recette applicative** : connexion des 9 comptes et parcours de chaque espace. Pour UX-04 : assignation, réassignation, puis clôture par le responsable. Pour le planning : proposition, validation et conflit. Contrôler les refus d'accès directs.
8. **Retour arrière** si la recette échoue :
   - option (a) : redéployer le SHA précédent. Les nouvelles tables sont ignorées et l'application reste fonctionnelle (503 contrôlés) ;
   - option (b) : restaurer le dump de l'étape 3.

   Pas de `DROP` manuel sans décision d'équipe.

## 4. Répétition locale du 16/12/2026 (PostgreSQL 16.15, base jetable, données synthétiques)

| Étape | Résultat |
|---|---|
| Schéma v1 → v8.1 + rôle `rcs_runtime`, recettes `rcs_postgres_recipe` et `rcs_postgres_ux01_recipe` | OK |
| Contrôle avant : v9 et v10 signalées absentes, `--expect-applied 10` → code 1, `--expect-applied 8.1` → code 0 | OK |
| UX-04 avant v9 : refus contrôlé `503 assignment_unavailable` | OK |
| `pg_dump -Fc` (116 entrées) | OK |
| v9 puis v10 appliquées **deux fois** (idempotence : simples NOTICE « already exists ») | OK |
| Contrôle après : v1 → v10 présentes, `--compare` → PASS (aucune ligne perdue) | OK |
| Recettes `rcs_postgres_ux04_recipe` et `rcs_postgres_planning_recipe` après migration | OK |
| Restauration du dump dans une base jetable, `--compare` → PASS, v9/v10 absentes (point de retour) | OK |

Ce sont les mêmes étapes que la CI `rcs-postgres-integration`, qui applique v9 puis v10 sur une base vierge. Les comptes ont été relevés à chaque étape.

## 5. Limites

- La base hébergée n'a pas été inspectée : il faut exécuter le contrôle de l'étape 2 avec ses identifiants, qui ne figurent pas dans le dépôt.
- La durée de verrouillage sur Neon n'est pas mesurée. Les migrations ne créent que des tables vides, donc l'impact attendu est faible, mais cela n'a pas été vérifié.
- Le POC PostgreSQL V2 (#66, RCS-42) est un sujet distinct : il n'est pas concerné par cette procédure.
