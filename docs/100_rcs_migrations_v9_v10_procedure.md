# 100 — Migrations PostgreSQL v9/v10 : procédure, sauvegarde, restauration et recette

Jira : RCS-30 (v9, assignation nominative), RCS-44 (v10, planification). À préparer avec Ayoub
(intégration, persistance, retour arrière). **État actualisé le 17/12 : migrations appliquées en préproduction Neon, voir §8.**
Procédure d'origine à valider avec Omar et Ayoub ; exception opérationnelle autorisée par la coordination exclusivement pour la préproduction académique après vérification des sauvegardes et du candidat.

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
- les droits accordés à `rcs_runtime`, y compris `USAGE` sur la séquence du journal de planning (v10), sans lequel un `INSERT` sur la colonne `BIGSERIAL` échouerait ;
- le nombre de lignes de chaque table `rcs_demo`.

La chaîne de connexion est lue uniquement dans `RCS_PREFLIGHT_DSN`, jamais en argument : elle n'apparaît donc ni dans l'historique du shell ni dans les journaux de CI.

```bash
export RCS_PREFLIGHT_DSN='…'                       # propriétaire du schéma, jamais committé
python scripts/rcs_pg_migration_preflight.py --json avant.json          # état + comptes
python scripts/rcs_pg_migration_preflight.py --expect-applied 8         # code 1 si v1…v8 manque (état hébergé attendu)
python scripts/rcs_pg_migration_preflight.py --compare avant.json apres.json  # code 1 si une table perd des lignes
```

## 3. Procédure proposée (à valider avec Ayoub)

1. **Gel** : annoncer la fenêtre de maintenance et arrêter les écritures de démonstration. Relever le SHA déployé.
2. **État initial** : lancer le contrôle avec `--expect-applied 8`. L'hébergé ne contient pas v8.1 : ce script est ajouté par #86 et a depuis été intégré dans `dev/governance-integration`. Si v1 à v8 ne sont pas toutes présentes, s'arrêter et analyser l'écart. Noter l'horodatage UTC exact (T0) : il sert au retour arrière par PITR.
3. **Sauvegarde** : `pg_dump -Fc -f robocare_AAAAMMJJ.dump <base>`, puis `--json avant.json` **immédiatement après** le dump. La sauvegarde est conservée hors dépôt.
4. **Test de restauration avant migration**, sur une base jetable et jamais sur la base hébergée : soit PostgreSQL 16 local, soit une branche Neon neuve créée pour l'occasion. Sur un PostgreSQL local neuf, créer d'abord le rôle `rcs_runtime` (`CREATE ROLE rcs_runtime NOLOGIN`), sinon les `GRANT` du dump échouent ; une branche Neon copie déjà les rôles. Commandes : `createdb robocare_restore && pg_restore --no-owner --exit-on-error -d robocare_restore robocare_AAAAMMJJ.dump` (les droits de `rcs_runtime` sont restaurés avec le dump), puis lancer le contrôle sur cette base avec `--expect-applied 8 --json restaure.json` et `--compare avant.json restaure.json`. Le résultat doit être PASS. Supprimer ensuite la base ou la branche jetable.
5. **Migration**, dans l'ordre et avec le rôle propriétaire du schéma `rcs_demo` (à confirmer avec Ayoub, voir §6) : `psql -v ON_ERROR_STOP=1 -f sql/rcs_demo_postgres_v8_1_event_index.sql`, puis v9, puis v10. v8.1 crée un index sur `demo_event` : `CREATE INDEX` pose un verrou `SHARE` bref qui bloque les écritures sur cette table pendant sa construction (quelques secondes pour le volume de démonstration), d'où le gel de l'étape 1.
6. **Contrôle après** : `--expect-applied 10 --json apres.json`, puis `--compare avant.json apres.json`. Le résultat doit être PASS, y compris le droit `USAGE` sur `rcs_demo.demo_planning_event_ordinal_seq`.
7. **Recette applicative** : connexion des 9 comptes et parcours de chaque espace. Pour UX-04 : assignation, réassignation, puis clôture par le responsable. Pour le planning : proposition, validation et conflit. Contrôler les refus d'accès directs.
8. **Retour arrière** si la recette échoue :
   - option (a), **redéployer le SHA relevé à l'étape 1**. L'ancien code ignore les tables v9/v10 et l'index v8.1, il ne renvoie pas de 503 et reste fonctionnel. Cette option ne vaut que si la recette de l'étape 7 n'a écrit aucun état `closed` ni événement `assign` dans `demo_resource` / `demo_event`, car l'ancien code ne sait pas les interpréter. Sinon, passer à l'option (b) ;
   - option (b), **restaurer l'état T0 côté Neon**, sans `pg_restore` sur la base existante (il échouerait sur des objets déjà présents et ne retirerait pas les tables v9/v10). Deux voies : la restauration à l'instant T0 (PITR) de la branche, dans la fenêtre d'historique de 6 h vérifiée pour RCS-91 ; ou une branche Neon neuve créée à T0, vers laquelle on bascule `DATABASE_URL` dans Render avant de redéployer le SHA de l'étape 1. Le dump de l'étape 3 reste la sauvegarde de dernier recours, à restaurer dans une base neuve comme à l'étape 4.

   Pas de `DROP` manuel sans décision d'équipe.

### Point de vigilance Render

Le dépôt contient désormais `.python-version` (`3.12.10`, venu de RCS-71). Render l'utilise pour choisir la version de Python. Avant le déploiement, vérifier que ce correctif exact est proposé par Render, ou fixer la variable d'environnement `PYTHON_VERSION` dans le service Render. Les roues installées sont `cp312` et restent compatibles avec n'importe quel 3.12.x.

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

- Avant le 17/12 la base hébergée n'avait pas été inspectée ; contrôles effectués depuis (voir §7–8). Les identifiants ne figurent pas dans le dépôt.
- La durée de verrouillage sur Neon n'est pas mesurée. Les migrations ne créent que des tables vides, donc l'impact attendu est faible, mais cela n'a pas été vérifié.
- Le POC PostgreSQL V2 (#66, RCS-42) est un sujet distinct : il n'est pas concerné par cette procédure.

## 6. Questions ouvertes (revue d'Ayoub du 16/12)

- **Rôle propriétaire Neon** qui applique v8.1, v9 et v10 et lance le contrôle : celui qui possède le schéma `rcs_demo` (propriétaire de la base Neon de préproduction), jamais `rcs_runtime`. Nom exact à confirmer par Ayoub depuis la console Neon, sans l'écrire dans le dépôt.
- **Retour arrière officiel** : la proposition est de retenir la restauration PITR à T0 ou la branche Neon neuve créée à T0 (option b de l'étape 8). À valider par l'équipe.

### Vérification locale du 16/12 (PostgreSQL 16, base jetable)

- `pg_dump -Fc` puis `pg_restore --no-owner --exit-on-error` dans une base neuve : restauration OK, `--compare` → PASS, droits de `rcs_runtime` présents.
- Retrait du droit `USAGE` sur `rcs_demo.demo_planning_event_ordinal_seq` : le contrôle signale v10 MISSING (code 1) ; droit rétabli : v10 OK (code 0). Le même scénario est ajouté à la CI `rcs-postgres-integration`.


## 7. Répétition effective sur copie Neon — 17/12/2026

Précontrôle de la base hébergée en lecture seule : v1–v8 35/35 objets/droits contrôlés présents, v8.1/v9/v10 absentes. Une copie isolée de la branche principale a été créée uniquement pour répétition (`rcs-migration-rehearsal-20261217`, expiration automatique 18/12 à 15 h heure de Paris ; plan Free maintenu). Aucun changement sur la branche principale ni donnée utilisateur exposée.

| Contrôle sur la copie | Résultat observé |
|---|---|
| Initial | 16 tables existantes, 24 lignes au total (agrégats seulement) |
| v8.1 → v9 → v10 | 8 instructions DDL/GRANT du HEAD #86, une transaction, succès |
| Réexécution des 8 instructions | Succès, idempotence |
| Comptes avant/après | Identiques pour chacune des 16 tables historiques, total 24 |
| Index v8.1, v9 et v10 | Présents |
| v9, v10, rôles | SELECT/INSERT présents ; UPDATE/DELETE absents pour runtime |
| Séquence v10 | USAGE présent |
| Nouvelles tables avant recette fonctionnelle | 0 ligne chacune |
| Branche principale après répétition | v8.1/v9/v10 toujours absentes |

Répétition sur clone Neon : applicabilité et isolement SQL, pas un test de restauration d'un dump complet ni recette fonctionnelle hébergée. Avant opération sur branche principale : gel écritures, sauvegarde et restauration/point de retour T0 éprouvé, contrôle exact, autorisation coordonnée et recette des neuf espaces. Render reste sur le SHA historique `9446d8a4f0ace10286d1cdd4f1ace89345aba7eb` (déploiement manuel, plan Free, Frankfurt) ; aucune migration principale ni redéploiement réalisé.

## 8. Exécution de préproduction — 17/12/2026 (exception de coordination)

- Candidat applicatif `a06b96f18c8dd14d33ecc0a2430e0c2bd089e83d`, 61/61 contrôles GitHub réussis. [Recette PostgreSQL 16](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/49943243651), [UX navigateur](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/49943243458), [Lia voix/vision](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/49943243395).
- Instantané Neon avant migration créé le 17/12 à 00:49:14 UTC ; restauration dans une nouvelle base isolée (sans remplacement de main Neon) réussie. Comparaison exacte des 16 tables, 79 colonnes, 24 lignes et empreintes de données identique. Instantané et branche restaurée expirent le 19/12 à 15 h (Paris). Il ne s'agit pas d'une restauration `pg_dump` distante ; la preuve locale de cette procédure reste §4.
- Base Neon de préproduction : application des huit instructions DDL/GRANT v8.1/v9/v10 en une seule transaction. Verrou SHARE NOWAIT des tables historiques, lock_timeout 2s, statement_timeout 15s ; contrôle des comptes et empreintes par rapport à la sauvegarde avant et après DDL dans la même transaction, échec entraînant rollback. Cela remplace le gel manuel des écritures pour cette migration additive et de faible volume. Aucun écrasement ou suppression des données historiques. Tous les contrôles post-migration vrais : index v8.1/v9/v10, droits SELECT/INSERT sans UPDATE/DELETE, USAGE séquence v10, nouvelles tables vides à l'instant de migration.
- Render, forfait Free, branche permanente `dev/governance-integration`, déploiement manuel `dep-dchj3tqvcj2c73c5rg1g`, terminé **live** à 00:52:13 UTC (01:52 Paris). Build réussi, Python 3.12.8 déjà fixé par environnement, schéma PostgreSQL vérifié au démarrage, 10 000 observations AI4I vérifiées, modèle CPU a généré une réponse de démarrage, endpoint `/healthz` répond `alive`, accueil privé visible. SHA précédent conservé : `9446d8a4f0ace10286d1cdd4f1ace89345aba7eb`. Aucun changement de plan ni des protections GitHub. 
- Recette fonctionnelle distante des neuf comptes et human UX/Lia non acquise : portail privé nécessite une clé de test et comptes autorisés. La CI automatisée synthétique est une preuve distincte. Aucune validation clinique, SLA ni ratification RCS-91/92/93 présumée. `main` GitHub demeure protégée, #53 nécessite approbation indépendante.
