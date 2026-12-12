# RCS-41 — MCD (règles de gestion, entités, associations, cardinalités)

Pilote : Omar · binôme : Gémima · relecteur : Elias. Le MLD et le SQL sont livrés par RCS-42.

✅ **MCD saisi dans JMerise (24/11), codes internes assainis et MLD généré (05/12)** : `docs/jmerise/RCS41_MCD_RoboCare.mcd`, ouvert et exporté avec l'application JMerise 0.6.3 (version étudiante ; le format sérialisé du fichier porte la version interne `0.5.B`), et son export `docs/jmerise/RCS41_MCD_RoboCare.png`. MLD PNG généré et comparaison documentaire au SQL : section 8 de [`25b_rcs41_mld_vs_sql.md`](25b_rcs41_mld_vs_sql.md). Le fragment SQL MySQL fourni par JMerise est incomplet (limitation de licence) et est conservé comme pièce `.txt`, non exécutable. Il reste la **relecture métier** (Elias) avant de clore le ticket.

![MCD RoboCare Sentinel — export JMerise](jmerise/RCS41_MCD_RoboCare.png)

## 1. Règles de gestion

| RG | Règle |
|---|---|
| RG1 | Une source de données fournit 0..n lots d'import ; un lot provient d'une seule source. |
| RG2 | Un lot est identifié de façon unique par l'empreinte SHA-256 du fichier (idempotence). |
| RG3 | Un lot contient 0..n observations ; une observation appartient à un seul lot. |
| RG4 | Un équipement possède 0..n observations ; une observation concerne un seul équipement ; (équipement, clé source) est unique. |
| RG5 | Une observation est scorée par 0..n analyses, au plus une par version de modèle. |
| RG6 | Une analyse produit 0 ou 1 alerte (si score ≥ seuil) ; une alerte provient d'une seule analyse. |
| RG6b | L'équipement d'une alerte est celui de l'observation analysée (revue d'Aminata, PR #19 : triggers SQL). |
| RG7 | Une alerte est décidée (validée/rejetée) par 0..1 utilisateur habilité (technicien, responsable). |
| RG7b | Une alerte validée ou rejetée a obligatoirement un décideur et une date de décision (revue PR #19 : `CHECK`). |
| RG8 | Une intervention est ouverte sur une alerte **validée** (ou un incident manuel : alerte nulle) ; une alerte peut donner 0..n interventions. |
| RG9 | Toute action sensible produit une ligne d'audit (acteur, événement, cible, horodatage UTC). |
| RG10 | Une exécution d'expérience (J1/J2) possède 1..n métriques ; une métrique est identifiée par (run, nom, split), `split` obligatoire (revue PR #19). |

## 2. MCD (notation Merise : cardinalités min,max côté entité)

```
SOURCE_DONNEES (0,n) ── FOURNIT ── (1,1) LOT_IMPORT
LOT_IMPORT     (0,n) ── CONTIENT ── (1,1) OBSERVATION
EQUIPEMENT     (0,n) ── MESURE ──── (1,1) OBSERVATION
OBSERVATION    (0,n) ── SCORE ───── (1,1) ANALYSE_MODELE
ANALYSE_MODELE (0,1) ── PRODUIT ─── (1,1) ALERTE
EQUIPEMENT     (0,n) ── CONCERNE ── (1,1) ALERTE
UTILISATEUR    (0,n) ── DECIDE ──── (0,1) ALERTE         [date, commentaire]
ALERTE         (0,n) ── OUVRE ───── (0,1) INTERVENTION
UTILISATEUR    (0,n) ── RESPONSABLE (1,1) INTERVENTION
EQUIPEMENT     (0,n) ── CIBLE ───── (1,1) INTERVENTION
EXPERIMENT_RUN (1,n) ── EVALUE ──── (1,1) EXPERIMENT_METRIC   [identification relative]
```

Entités et identifiants : SOURCE_DONNEES(**id**, nom, url, licence, catégorie, date_verif) ;
LOT_IMPORT(**id**, fichier, sha256, nb_lignes, nb_acceptées, nb_rejetées, nb_doublons, importé_le) ;
EQUIPEMENT(**id**, type, modèle, site, criticité, état, est_fictif) ;
OBSERVATION(**id**, clé_source, air_temp_k, process_temp_k, rpm, torque_nm, tool_wear_min, label, label_origine) ;
ANALYSE_MODELE(**id**, model_version, score, seuil, créé_le) ; ALERTE(**id**, gravité, statut, créé_le) ;
INTERVENTION(**id**, statut, compte_rendu, créé_le) ; UTILISATEUR(**id**, pseudonyme, rôle) ;
AUDIT(**id**, acteur, événement, cible, horodatage) ; EXPERIMENT_RUN(**id**, jalon, config, seed, matériel, commit_sha, créé_le) ;
EXPERIMENT_METRIC(**nom**, **split**, valeur, unité) — identifiant relatif : (run, nom, split), lien `(1,1)` vers EXPERIMENT_RUN.

L'association MESURE_RUN est renommée **EVALUE** pour ne pas être confondue avec MESURE (équipement–observation) dans JMerise.

AUDIT est volontairement non relié par clé étrangère (journal append-only, la cible est textuelle).


## Alignement SQL canonique (#19)
Le champ documentaire `EXPERIMENT_RUN.commit_sha` reprend le nom SQL canonique ; il est déjà aligné dans le binaire `.mcd` et dans le PNG (contrôlé par `tests/test_rcs41_mcd.py`). Les codes internes hérités du modèle d'exemple (`CLIENT`, `PASSER PAR`, `NUM`) ont été renommés le 05/12 et les 22 cardinalités relevées dans le fichier (section 8.2 de 25b). Le binaire conserve en cache le script SQL de démonstration du modèle d'exemple JMerise (`CLIENT`, `COMMANDE`, `DEPOT`) : ce texte n'appartient à aucun objet du MCD, il est écrasé à la prochaine conversion et n'a pas été utilisé. Elias doit valider visuellement la V1.
Alerte et observation liée doivent partager l'équipement ; décision terminale avec acteur et date ; clé métrique (run_id, nom, split non nul). RG10 : 0..n en SQL ; 1..n à la clôture est une cible non implémentée (aucun statut de run). RG7 : rôle habilité contrôlé côté application, pas par la FK SQL. RG8 : alerte validée contrôlée côté application, pas par la FK SQL ; intervention manuelle sans alerte non exposée par l'API RCS-50. RG6 : le score >= seuil est une règle métier non imposée par le DDL. Audit append-only par convention, non garanti en SQL.

```mermaid
erDiagram
 SOURCE_DONNEES ||--o{ LOT_IMPORT : fournit
 LOT_IMPORT ||--o{ OBSERVATION : contient
 EQUIPEMENT ||--o{ OBSERVATION : mesure
 OBSERVATION ||--o{ ANALYSE_MODELE : score
 ANALYSE_MODELE ||--o| ALERTE : produit
 EQUIPEMENT ||--o{ ALERTE : concerne
 UTILISATEUR o|--o{ ALERTE : decide
 ALERTE o|--o{ INTERVENTION : ouvre
 UTILISATEUR ||--o{ INTERVENTION : responsable
 EQUIPEMENT ||--o{ INTERVENTION : cible
 EXPERIMENT_RUN ||--|{ EXPERIMENT_METRIC : evalue
```

Note : `||--|{` traduit RG10 (1..n métriques par run). Le SQL accepte encore 0 métrique tant qu'un run n'est pas clos (aucun statut de run en v1) ; cette réserve d'implémentation ne change pas la cardinalité conceptuelle.

Diagramme Mermaid de lecture rapide ; la référence est l'export JMerise ci-dessus. Les types JMerise reprennent ceux du schéma SQL de la PR #19 (TEXT → VARCHAR borné, REAL → DECIMAL, INTEGER 0/1 → BOOLEAN au niveau conceptuel).

## 3. Export JMerise

| Fichier | Contenu |
|---|---|
| `docs/jmerise/RCS41_MCD_RoboCare.mcd` | MCD ouvert/exporté avec JMerise 0.6.3 (version interne du format : `0.5.B`) : 11 entités, 11 associations, 22 liens et cardinalités, règles de gestion RG1 à RG10 (avec RG6b et RG7b) dans les propriétés du MCD |
| `docs/jmerise/RCS41_MCD_RoboCare.png` | Export image du MCD complet depuis JMerise |

Ouvrir : JMerise → Fichier → Ouvrir → `docs/jmerise/RCS41_MCD_RoboCare.mcd`. Le 05/12, « Vérifier le MCD » répond « le MCD est Correct », puis la conversion (F9) produit le MLD exporté dans `docs/jmerise/RCS41_MLD_RoboCare.png` (et ses deux captures complémentaires).

MLD PNG et comparaison au SQL canonique : [`25b_rcs41_mld_vs_sql.md`](25b_rcs41_mld_vs_sql.md). La section 8 confronte le MLD réellement généré par JMerise à cette grille et aux schémas SQLite et PostgreSQL (11 tables, 11 FK identiques). Le fragment SQL MySQL exporté est incomplet et n’est pas une preuve d’exécution ni un schéma canonique ; il est archivé sous `docs/jmerise/RCS41_MLD_RoboCare_jmerise_mysql_export_incomplet.txt`. La table de correspondance des noms accentués/ASCII et les écarts entre SQLite et PostgreSQL figurent dans le même document.

## Périmètre v1 et évolution v2

Le guide BDD du 25/11/2026 reçu d'Omar propose une cible PostgreSQL 16 / stockage objet / Parquet (médaillon Bronze/Silver/Gold) et un brouillon SQL multimodal de 30 tables. Ce brouillon n'est pas une livraison de cette PR, ni une preuve de migration ou de validation collective. Conserver la v1 SQLite/AI4I, traiter MCD v2 et MPD PostgreSQL dans les compléments RCS-41/RCS-42 ou un ticket dédié après arbitrage d'équipe ; les préparations V2 sont à réaliser sur la branche permanente `dev/data-benchmark` sans remplacer le POC ni dupliquer la PR #18. La comparaison JMerise v1/SQL reste requise.
