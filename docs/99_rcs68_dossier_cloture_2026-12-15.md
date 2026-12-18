# RCS-68 / RCS-95 — Dossier de clôture pour la soutenance du 18 décembre 2026

Instantané historique du 15/12 (§1–6), complété par les relevés opérationnels du 16/12 (§7–8) et du 17/12 (§9). Préparatoire, non ratifié. En cas de divergence, suivre le dernier relevé daté du 18/12 en fin de document, puis le §10 ; les instantanés plus anciens restent historiques. Ce dossier complète les livrables existants sans les remplacer. Démonstration sur données fictives, aucune qualification clinique.

## 1. Références à figer pour le jour J

| Preuve | Référence | Portée |
|---|---|---|
| Application intégrée | [#83](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/83), c768d49f2911c5cd2182c6d0c6da488657bc8e04, 33/33 workflows réussis | Candidat local, non fusionné |
| Socle | #53, 72559e1721d0b760708bcdb989036a3383c29a63, 41/41 | Revue par domaines encore nécessaire |
| TP09 | #81, abbb73d60b63219f196898b8f4431157c3de36f0, 27/27 | Refus pré-appel tracés, pas de trafic live |
| Render | 9446d8a4f0ace10286d1cdd4f1ace89345aba7eb ; dep-dcd8n6jm8hqs7386fd10 | MVP historique, recette 9/9 documentée le 10/12 |
| RCS-91 | #73, 734865e59a471478895e723526edf283e00d4e9f | Correction stockage, ratification non obtenue |
| RCS-95 | #82, b32d54a2496da2fc4a876defb65f4fbeca493b95, 24/24 avant ce dossier | GO historique seulement |
| Jira | 42 terminés, 24 en revue, 29 en cours, 95 total | Aucun statut forcé |
| GitHub | 19 PR ouvertes dont 18 brouillons ; 30 branches | 7 branches permanentes à conserver ; pas de suppression prématurée |

## 2. Arbitrages et portes avant mise en ligne

- RCS-91 : A local CPU sous conditions, C si une condition manque ; B distant non autorisé. PostgreSQL préproduction distinct de SQLite V1 local et du POC #66. Recueillir les cinq avis nominatifs réels, droits/licences, matériel, budget et topologie ; pas de vote présumé.
- Fusion : #53 puis #75→#76→#77→#78→#79→#80→#83 dans l'ordre des bases et revues ; après chaque fusion vérifier graphe, checks et modifications. #18/#66 distincts. #81 reste séparée jusqu'à harmonisation RCS-89. #52→#50→#51 après gel/validation.
- Avant Render : confirmer révision approuvée et migrations PostgreSQL nécessaires (v8.1, v9, v10), sauvegarde vérifiée et restauration testée, droits, politique de secrets, licences runtime, plan Free, healthz, démarrage et frontière de l'inférence. Aucun accès public à Ollama. Exécuter migrations seulement sur environnement autorisé, avec retour arrière testé. Ne pas supprimer le déploiement historique.
- Après déploiement autorisé : contrôler SHA exact, HTTPS, healthz, comptes de test, droits négatifs, neuf rôles, planning, QR, historique, stock, indisponibilité réseau, confidentialité et journalisation. En cas d'échec critique revenir au dernier déploiement sain selon procédure validée. Ne pas déclarer la CI comme recette distante.
- Stripe : sandbox et secrets test autorisés uniquement. Parcours achats→finance→Checkout test→relecture complète/paid ; aucun paiement réel, aucune livraison automatique. Si non configuré, démontrer le workflow fictif et annoncer la limite.

## 3. Preuves scientifiques et limites à présenter

J1 mini-DDPM 1D (RCS-57), 48 signaux synthétiques d'entraînement, 8 test, seed 42, deux époques ; run aefedbf6d93e. MSE prédiction du bruit base 3,00825 vs conditionnement temporel 1,72806. MSE reconstruction base 4,00753 vs adaptée 4,10161 : l'amélioration de prédiction du bruit n'implique pas une meilleure reconstruction. Source: experiments/results/rcs57_diffusion_variants.json et docs/10_rcs57_diffusion_j1.md. Reproductibilité logicielle, pas de validation de panne ou bénéfice clinique.

AI4I : 10 000 lignes, 339 labels de panne, proxy industriel. #25 exploratoire (10 cas non gelés, correction de rappel non régénérée). Acoustique MIMII (docs/70_rcs_mimii_spectral_benchmark.md) : 70 lignes, 30/20/20, ventilateur industriel unique, score spectral accuracy 0,85 / AUROC 0,91 vs baseline 0,50 / 0,55. Échantillon très petit, pas de généralisation médicale.

J2 Multi-LLM : #52 90 mesures historiques, correctif no-RAG sans rejeu ; #50/#51 coûts/CO2e et score proxy exploratoires. Cas T01–T10 non gelés, PASS métier, coûts complets et décision RCS-79 ND/NO_GO. Recette Windows du modèle A SmolLM2 : 3172 ms, réponse incohérente. Ne pas généraliser à B. Les tests de TP09 sont synthétiques. Ne pas inventer de coût, énergie, gain ou SLO.

Pour un benchmark confirmatoire : geler les cas, corpus, modèles distincts et digests, seuils et droits avant campagne, mêmes conditions mono A/B/V2, preuves et appréciation humaine, coût et p95 cohérents. Aucune campagne live avant autorisation collective.

## 4. Déroulé de démonstration de repli (proposition 6 minutes)

1. 0:00–0:45 : problème métier et périmètre synthétique ; neuf rôles, QR ≠ télémétrie.
2. 0:45–1:45 : parc et quatre états ; scanner SIM-005 sans mesure (gris), respirateur prioritaire, fiche et provenance.
3. 1:45–3:00 : responsable crée/assigne un créneau fictif, désassigne/réassigne ; technicien démarre puis termine sa propre intervention. Vérifier historique.
4. 3:00–4:00 : stock, cinq scénarios fictifs (soumise 70 €, approuvée 165 €, commandée 240 €, réceptionnée 580 €, refusée 2500 €), réception change le stock, refus hors montants. Stripe test uniquement si connecté.
5. 4:00–5:00 : QR vers SIM-006 après authentification, test accès refusé ; RoboCare AI question d'identité puis outil métier, distinguer résultat d'outil et génération. Si voix/modèle indisponible utiliser texte, aucune simulation cachée.
6. 5:00–6:00 : J1/J2, résultats/limites, architecture cible, GO/NO-GO.

Candidat local historique de repli du 15/12 (le §7 indique le candidat actuel) : https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/archive/c768d49f2911c5cd2182c6d0c6da488657bc8e04.zip . Extraire dans un nouveau dossier, conserver l'ancien. Avec Python 3.12 et données fictives seulement, exécuter depuis la racine :

```powershell
python scripts/run_rcs_mvp.py --seed-inventory-demo --state-dir "$env:LOCALAPPDATA\RoboCare-Soutenance-20261218"
```

Dossier neuf ; au deuxième lancement retirer --seed-inventory-demo. AI4I absent n'empêche pas le MVP ; option --download-ai4i uniquement si nécessaire. Pour QR local ouvrir http://127.0.0.1:8765/#asset=SIM-006 depuis le navigateur du PC (le localhost du téléphone n'est pas celui du PC). Le QR HTTPS cible https://robotcare-sentinel.onrender.com/connexion#asset=SIM-006 n'est fonctionnel pour ouverture de fiche qu'après déploiement et recette du candidat ; ne pas exposer le serveur local. Aucun jeton ni secret dans le QR. Préparer captures datées hors données sensibles et vidéo de repli après recette réelle, pas de faux enregistrement.

## 5. Rapport et slides — plan proposé, durée à adapter à la consigne

Rapport : résumé, problématique, objectifs et périmètre ; architecture réelle/cible et données ; J1 diffusion ; J2 Multi-LLM/RAG ; parcours métier et sécurité ; TP05 FinOps/Green AI ; TP08/TP09 ; résultats, limites et décision ; contributions, références, annexes (SHA, CI, protocole, captures autorisées). 
Slides : (1) problème et objectif ; (2) parcours métier ; (3) architecture et données ; (4) J1 ; (5) J2 et évaluation ; (6) sécurité/coûts/observabilité ; (7) démonstration ; (8) bilan et perspectives. Répétition : chaque membre explique son propre lot et les limites ; préparer les questions QR/IoT, gris, choix A/B, coût ND, rôle responsable, Stripe test et distinction CI/validation scientifique.
OneDrive : consolider dans l'arborescence existante (CDC, bibliothèque, feuille de route, équipe, sources, résultats, rapport, présentation, vidéo, ZIP), sans doublons ni écrasement ; exporter depuis le dernier commit approuvé et joindre un manifeste de versions. Synchronisation réelle non effectuée : accès/dernière archive requis.

## 6. Épuration et clôture

Conserver main, gh-pages et les cinq dev/* permanentes. Branches temporaires : ne supprimer qu'après fusion ou archive vérifiée (SHA, PR, preuve d'absence de delta unique, accord propriétaire). Les historiques non fusionnés #11/#26/#37/#55 nécessitent conservation de provenance. Le correctif ancien de duplication de tests est candidat à suppression, pas supprimé. Clore uniquement les tickets dont tous critères et avis indépendants sont attestés. Ce dossier ne modifie aucun statut.


## 7. Premier relevé opérationnel du 16/12/2026 — historique, actualisé au §8

| Lot | SHA / preuve vérifiée | Porte restante |
|---|---|---|
| Socle #53 | `1a624ee11641da415405cc94491f4188ea082bad`, 43/43 workflows | Revue indépendante par périmètre, pas fusionné |
| Candidat #86 | `c73e6e57b4f0ae3fa1ff7262a6fea1310c1bb0dc`, 40/40 workflows | Revue humaine neuf rôles, levée du CHANGES_REQUESTED, arbitrage #85 |
| JMerise V1 #18 | fusion main `420510f5c37106e631559188d972a252412ca79a`, RCS-41/42 terminés | Pas une adoption PostgreSQL V2 |
| Topologie RCS-91 | #73 fusionnée ; `dev/platform-monitoring` `0cbda7494fe0fe0dffb402fbf9d1a6ff1ba7c321` | §9 non ratifié, aucun workflow associé retourné sur ce dernier SHA au relevé |
| Charge/reprise #74 | `ed5785ed549d85400c998d86eeeeff24166109fc`, 27/27 | Protocole préparatoire, RTO <= 60 s proposé et non mesuré |
| TP09 #81 | `abbb73d60b63219f196898b8f4431157c3de36f0`, 27/27 | Revue indépendante et contrat RCS-89 |
| Dossier #82 | HEAD avant ce complément `7e49b756815aff34c5728b92a23f1e9f4cfb17ef`, 24/24 | Nouvelle CI après ce complément, revue documentaire, ratification distincte |
| Render | `9446d8a4f0ace10286d1cdd4f1ace89345aba7eb`, deploy `dep-dcd8n6jm8hqs7386fd10` live, terminé le 10/12 | Aucun déploiement du candidat constaté |
| Jira | 44 terminés, 22 en revue, 29 en cours sur 95 | Critères et revues encore nécessaires |
| GitHub | 12 PR ouvertes, 22 branches dont 7 permanentes | 15 temporaires restantes, 9 avec PR ouverte |

**Convergence actualisée :** #75–80/#83 fermées comme remplacées, leurs commits conservés dans `dev/data-benchmark`. Après validation du socle #53 et de la refonte #86, vérifier les bases, HEAD et CI à chaque fusion ; ne pas superposer les deux shells #85/#86. La proposition React progressive du §9 de `docs/98_rcs_refonte_ux_ui.md` est non ratifiée. Pour la soutenance, préserver le candidat #86 déjà testé indépendamment de #85. Le correctif profil (verrou réentrant et isolation des noms de demande) est présent dans le candidat ; aucune persistance durable du nom revendiquée.

**ZIP du candidat actuel :** https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/archive/c73e6e57b4f0ae3fa1ff7262a6fea1310c1bb0dc.zip . Extraire dans un nouveau dossier et utiliser un dossier d'état neuf spécifique à cette version ; ne pas écraser la démo précédente. Les commandes et limites du §4 restent applicables, sous réserve de recette locale humaine. Le formulaire de connexion est unifié : identifiant ou adresse de démonstration réservée, mot de passe transmis séparément, rôle serveur. Aucun secret à inclure dans les livrables.

**Migrations :** le candidat contient `sql/rcs_demo_postgres_v8_1_event_index.sql`, `sql/rcs_demo_postgres_v9_assignment.sql`, `sql/rcs_demo_postgres_v10_planning.sql` ; vérifier l'état effectif et les dépendances avant toute opération distante, sauvegarde/restauration et autorisation spécifiques. Le POC V2 `sql/postgresql/v2/` reste distinct et ne doit pas être appliqué automatiquement.

**Épuration :** neuf branches supprimées par Gémima via script après simulation et vérification d'ascendance ; GitHub confirme 22 branches restantes. Ne pas archiver publiquement ni réintégrer les anciennes traces de #11/#26/#37 avant traitement de la confidentialité historique. #55 a été remplacée par #56 sans fusion ; vérifier la conservation de provenance hors réintroduction du service concurrent. Le fix RCS-81 a un fichier identique au socle, mais un commit divergent. Aucune autre suppression autorisée par le seul tableau.

**Décision à présenter tant que les portes restent ouvertes :** démonstration pédagogique locale sur données synthétiques, GO historique du MVP hébergé dans son périmètre constaté, NO-GO pour preuve canonique d'inférence/charge/reprise non réalisée et pour production clinique. Pas de dépense, migration, déploiement ou ratification implicite. Ne pas présenter le QR hébergé comme opérationnel sur le candidat tant que la recette distante n'est pas prouvée. OneDrive non synchronisé lors de ce relevé.


## 8. Relevé après consolidation Omar — 16/12/2026

Le dossier porte désormais le numéro 99 pour éviter la collision avec `docs/98_rcs_refonte_ux_ui.md` de #86. Les §1–7 sont des instantanés historiques, non des instructions de fusion actuelles.

| Lot | Dernier état vérifié |
|---|---|
| #53 socle | `e9c0666abf244685436c1efcc53a8dd1fc3eada8`, 44/44 workflows ; revue ciblée Omar favorable (RCS-65/90), approbation globale encore attendue |
| #86 candidat | `aa4bf83096edcbaf112db12f57bdb505b25d262a`, 40/40 workflows ; 0 retard sur le socle au relevé, revue indépendante requise |
| #25/#50/#51/#52/#66 | Fermées sans fusion main ; 0 commit unique sur leurs branches par comparaison avec dev/data-benchmark ; historique et conditions de validation conservés dans #86 |
| RCS-65 | Terminé(e) après revue Omar ; scénarios pédagogiques -74/+17/+351 % non mesurés, ni budget ni GO |
| RCS-71 | Revue en cours ; reproduction AI4I raw/physics seeds 0/1/2 réussie (run 49751579024, artefact 16976754032), aucun gel rétroactif |
| GitHub/Jira | 7 PR ouvertes ; 22 branches dont 7 permanentes ; 45 terminés, 25 en revue, 25 en cours |

**Ordre de convergence courant :** #53 puis #86 après validation indépendante ; l'ancien ordre #52→#50→#51 est caduc puisque les trois PR sont fermées et regroupées. Conserver les portes scientifiques RCS-64/71/77/82 ; la fusion du candidat ne constitue pas un PASS humain ou une nouvelle campagne. Le POC PostgreSQL V2 #66 reste expérimental, distinct de V1 et des migrations applicatives v9/v10. Proposition à ratifier : conserver le POC sans adoption ni migration V2 avant la soutenance ; préserver #86 comme référence fonctionnelle et reporter la migration progressive React #85 après stabilisation, sans fusion des shells concurrents. Aucun accord collectif présumé.

Candidat local épinglé à ce relevé : https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/archive/aa4bf83096edcbaf112db12f57bdb505b25d262a.zip . Recette humaine requise. Cinq branches supplémentaires (#25/#50/#51/#52/#66) ont une ascendance intégralement conservée ; le propriétaire prévoit leur suppression après fusion de #86. Pas de suppression constatée. Render et les portes RCS-91/95 restent inchangés. Aucun déploiement, nouvelle dépense ou migration autorisé par cette mise à jour.


## Relevé GitHub complémentaire — 16/12/2026 après revue des PR

État du dépôt contrôlé sur GitHub :
- **7 PR ouvertes** : #53, #56, #74, #81, #82, #85 et #86.
- **15 branches** au total : les 7 branches permanentes convenues et 8 branches temporaires. Les branches temporaires ne doivent être supprimées qu'après vérification de leur contenu et de leur lien avec une PR.
- CI observée sur les HEAD contrôlés : #53 44/44, #56 27/27, #74 27/27, #81 27/27, #82 24/24, #86 40/40. Ces résultats ne remplacent pas les approbations ni les recettes métier/scientifiques.
- #85 a reçu un correctif d'accessibilité du combobox de navigation (HEAD `5b425cb663f719f88b39e1347b86beb983e7ea33`). Le workflow React dédié est en attente au moment de ce relevé. L'absence de `package-lock.json` demeure une réserve : générer un lockfile npm vérifié puis utiliser `npm ci` avant fusion.
- #86 reste une PR de consolidation à faire relire sur son HEAD courant ; l'ancien verdict `CHANGES_REQUESTED` doit être réexaminé par son auteur.
- #53 reste ouverte ; les protections de `main` exigent une approbation indépendante et les validations par domaine. Aucun déploiement Render, migration distante ou GO clinique ne découle de ces CI.

Ce relevé est un état GitHub horodaté, pas une ratification RCS-91/RCS-95 ni une décision de fusion.


### Addendum CI après mise à jour documentaire — HEAD `415c753a2a8cba902370fc39b707accdbe26e8a5`

La mise à jour du présent dossier a déclenché de nouveaux contrôles sur #82. Au relevé, **22 exécutions** sont associées à ce HEAD : 1 succès, 2 en cours et 19 en attente. Le résultat historique 24/24 mentionné ci-dessus concerne le HEAD précédent `5ab41e5`, et ne doit pas être reporté sur ce nouveau commit. Attendre la fin des workflows avant de considérer la validation CI de cette mise à jour documentaire comme acquise.

## Relevé opérationnel du 17/12/2026 — convergence et précontrôle distant

Ce relevé remplace les états GitHub et précontrôles anciens, mais ne constitue pas un GO collectif.

| Lot | HEAD vérifié | Workflows pull_request réussis |
|---|---|---:|
| #86 | `0536741bc37dedfd122d8a6b7b37724d3fc84366` | 40/40 |
| #85 | `5b425cb663f719f88b39e1347b86beb983e7ea33` | 35/35 |
| #53 | `e9c0666abf244685436c1efcc53a8dd1fc3eada8` | 44/44 |
| #56 après fusion #74 | `47b387e1c017d790065c5aca2e54386986b814ba` | 30/30 (+ 1/1 push) |
| #81 | `abbb73d60b63219f196898b8f4431157c3de36f0` | 27/27 |
| #82 avant ce relevé | `8e7383d06c04e106a3231bbf795da2157b0e4178` | 24/24 |

#74 est fusionnée dans `dev/genai-diffusion-llm` après approbation formelle d'Ayoub sur `ed5785e`. La branche temporaire a disparu ; l'historique est conservé dans le commit de fusion. Six PR ouvertes et treize branches restantes (sept permanentes, six temporaires). Les nombres de workflows ci-dessus sont distincts des nombres de checks individuels GitHub.

### Arbitrage de livraison proposé

#85 modifie 16 fichiers, #86 en modifie 166, dont quatre chemins communs : `.gitignore`, `src/rcs/demo_api.py`, `src/rcs/ui/demo_roles.html`, `src/rcs/ui/demo_roles.js`. Les deux candidats introduisent des shells concurrents. **Recommandation pour le rendu :** #86 comme référence fonctionnelle, #85 comme chantier React progressif séparé, sans superposition ni suppression de ses contributions. #85 reste conditionné à un lockfile npm, `npm ci`, recette clavier/lecteur d'écran et test des rôles. La décision collective n'est pas présumée. Après les revues requises : intégrer #86 dans `dev/governance-integration`, contrôler à nouveau l'ensemble de #53 sur le nouveau HEAD, puis fusionner #53 dans `main` uniquement après approbation indépendante et CI verte. Le candidat complet est disponible sous forme d'archive épinglée : https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/archive/0536741bc37dedfd122d8a6b7b37724d3fc84366.zip .

### Précontrôle Neon (effectivement réalisé, lecture seule)

Base PostgreSQL 16.16 en région UE, schéma `rcs_demo` présent (16 tables), rôle runtime présent et rôle connecté propriétaire du schéma. Requête de catalogue comparant les objets, colonnes, index et GRANT attendus du candidat #86 (45 contrôles extraits des 11 fichiers SQL, sans lecture des données des utilisateurs ni exposition de secrets).

| Version | Contrôles présents / attendus | Conclusion |
|---|---:|---|
| v1 | 13/13 | Présent |
| v2 | 4/4 | Présent |
| v3 | 3/3 | Présent |
| v4 | 3/3 | Présent |
| v5 | 3/3 | Présent |
| v6 | 2/2 | Présent |
| v7 | 4/4 | Présent |
| v8 | 3/3 | Présent |
| v8.1 | 0/1 | Index absent |
| v9 | 0/4 | Table, index et droits absents |
| v10 | 0/5 | Table, index, droits et USAGE de séquence absents |

**35/35 contrôles historiques v1–v8 présents.** Aucun DDL/DML n'a été exécuté. Ce contrôle ne remplace pas le script complet `rcs_pg_migration_preflight.py`, les comptes de lignes avant/après, le gel des écritures ou la sauvegarde et restauration testée. Les quatre remarques d'Ayoub sur la procédure sont traitées dans les sources du HEAD #86 (ordre v8.1 → v9 → v10, contrôle de séquence, rollback, environnement de restauration), à confirmer par revue actuelle ; aucune migration distante autorisée sur la seule base de ce relevé. Le POC V2 reste distinct et non adopté.

### Nettoyage et clôture

- `fix/rcs81-test-duplication-20261208` : un commit divergent mais le fichier `tests/test_rcs81_tp05.py` est identique au socle (blob `7134c137296501e70dd5280a4397fcbc63197c1d`). Correction conservée ; décision de suppression par coordination après conservation de la provenance.
- `fix/pages-public-smoke-v9-20261214` : un commit divergent par rapport à `gh-pages`, mais le workflow actuel contient les contrôles de publication actualisés et cinq cartes vidéo au lieu de quatre. Ne pas réintroduire l'ancienne version ; confirmer suppression avec la coordination.
- `feature/RCS-92-tp08-inference` : 19 commits uniques, PR #55 remplacée par #56 sans fusion, six chemins historiques distincts ; préserver tant que l'archivage de provenance n'est pas validé.
- RCS-91 : architecture et seuils documentés, ratification collective manquante. Parcours A local proposé, repli C si une condition manque. RCS-93/94 : protocole intégré mais charge/reprise non exécutées. Aucun nouveau résultat scientifique, coût réel, passage en production clinique ni nouveau déploiement Render revendiqué.
- RCS-95 : décision préparatoire et conditions d'acceptation restent ouvertes. Les tests de la CI ne constituent pas une recette humaine des neuf profils ni une validation WER sur voix humaines.


## 9. Relevé du 17 décembre 2026 pour la soutenance

**Décision proposée au jury.** La démonstration sur données fictives est reproductible en environnement isolé. La validation clinique et la mise en production restent exclues. Aucune ratification collective n’est présumée.

### Versions et périmètre

- [Application #53](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/53), [92aad81](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/commit/92aad81e0bd85f6b6efad17b28b69ebf80e88419). Les 52 workflows ont réussi. La revue indépendante reste ouverte. [Chromium](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/50036240963) couvre neuf profils, l’accueil sans clé, la connexion, les indicateurs de Lia, la déconnexion et le refus des requêtes anonymes. Une session de plus d’une heure peut exiger une reconnexion en raison du cookie de passerelle.
- [Service Multi-LLM #56](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/56), ede3742. Les 32 workflows ont réussi. Le test de journalisation HTTP utilise des clients simulés. L’approbation du commit 9f8c63c ne couvre pas cette révision. La PR reste en brouillon.
- [PostgreSQL](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/50036241139) valide les migrations jusqu’à v10 et quatre séries de quatre tests. Le test opérateur Azure rapporté dans [RCS-91](https://gemimakerenondelepourou.atlassian.net/browse/RCS-91) a retrouvé la préférence 37 après redémarrage, puis restauré 80. Le retour de l’API authentifiée a pris 18,522 s. Cette mesure porte sur la version hébergée antérieure.
- La racine des deux sites affichait encore la clé lors du contrôle. La [configuration Azure](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/50036240109) a passé la CI. Le déploiement depuis main nécessite une activation explicite. Render reste sur a06b96f au dernier contrôle.

### RCS-92. Inférence sur CPU

[Exécution 50036240117](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/50036240117) et [métadonnées brutes](../evidence/rcs92/50036240117/smoke.json). Le service c2a93e5 tourne en boucle locale sur un runner CPU Ubuntu 24.04, Python 3.11, PyTorch 2.8.0. Pour reproduire le test, utiliser le [workflow épinglé](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/blob/92aad81e0bd85f6b6efad17b28b69ebf80e88419/.github/workflows/rcs92-http-cpu-integration.yml) avec les deux valeurs de matrice A et B. Le téléchargement des poids précède la génération hors ligne.

| Modèle | Santé / disponibilité / génération | Aller-retour HTTP | Correspondance exacte au cas de test |
|---|---|---:|---|
| SmolLM2 135M | 200 / 200 / 200 | 3 992,117 ms | Non |
| Qwen2.5 0,5B | 200 / 200 / 200 | 6 278,600 ms | Oui |

Chaque modèle a refusé les quatre requêtes de contrôle avec le statut 403. Une seule génération par modèle ne suffit pas pour classer leur qualité. La comparaison exacte ne mesure pas l’équivalence de sens. Les tests Azure rapportés sur LFM2-350M concernent un autre modèle. Les deux générations ont abouti en 6,920 s en français et 3,612 s en anglais, avec une réponse française jugée peu pertinente.

### RCS-93 et RCS-94. Charge et reprise

Le [test de charge](../evidence/rcs93/92aad81_business_api.json) se reproduit par `python scripts/demo_platform_load.py` sur 92aad81. Le p95 passe de 1,005 à 3,610 ms entre un et cinq clients. Les quarante réponses sont conformes. La cible est l’API métier SQLite, sans génération.

Le [retour arrière](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/50035794205) conserve le dossier et révoque les sessions sur deux versions historiques du service SQLite. Pour valider le service IA, il manque une mesure à deux paliers sur le même modèle et une panne contrôlée avec nouvelle trace de génération après reprise.

### Démonstration et limites

Présenter un dossier fictif, ouvrir les indicateurs du technicien et demander à Lia de résumer les faits. Comparer les sources et la réponse, puis montrer la décision humaine. Pour le volet scientifique, utiliser la [comparaison AI4I](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/blob/92aad81e0bd85f6b6efad17b28b69ebf80e88419/docs/32_rcs71_baseline_vs_diffusion.md). La diffusion est en tête sur les mesures brutes et le z-score sur les variables physiques. Les essais industriels restent exploratoires.

## 10. Candidat du 17 décembre après correction du renouvellement

Le [commit ac98776](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/commit/ac98776d1ca1059e1c05b645a7b9dc45395b8d17) complète le §9 et remplace 92aad81 comme candidat de la PR #53. Le déploiement reste à vérifier séparément. Le statut des contrôles de cette révision est visible dans [GitHub Actions](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/commit/ac98776d1ca1059e1c05b645a7b9dc45395b8d17/checks).

### Session et droits

Le cookie de passerelle est renouvelé sur une réponse 200 du serveur à une demande de renouvellement authentifiée. Un refus ne crée aucun cookie. Le [test de régression](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/blob/ac98776d1ca1059e1c05b645a7b9dc45395b8d17/tests/test_rcs_render_preview.py) vérifie que la limite applicative de huit heures reste effective. La [recette Chromium](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/50039441442) et l’[intégration PostgreSQL](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/50039441983) ont réussi.

Sur la copie de travail ac98776, placer [recette_sessions.py](../evidence/rcs68/ac98776/recette_sessions.py) à la racine et lancer `python recette_sessions.py` avec Python 3.12 sans optimisation. Le script utilise uniquement des identités synthétiques locales et une horloge simulée. [Neuf profils sur neuf](../evidence/rcs68/ac98776/roles.json) retrouvent leur rôle après 3 601 secondes. L’ancien cookie est refusé. Seul l’administrateur accède à la liste des comptes. Chaque déconnexion invalide le jeton.

### Résultats distincts des tests de modèle et de service

- [Exécution CPU](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/50039441567) et [métadonnées](../evidence/rcs68/ac98776/cpu.json). SmolLM2 répond en 4 230,715 ms et Qwen2.5 en 6 860,203 ms. Seul Qwen reproduit exactement la sortie attendue. Un cas par modèle, service c2a93e5 sur boucle locale.
- RCS-61. Lancer deux fois `python -m src.run_baseline_mono`, avec `--out experiments/results/replay` la seconde fois. Les empreintes des [premiers résultats](../evidence/rcs68/ac98776/rcs61_baseline_mono_summary.json) et du [rejeu](../evidence/rcs68/ac98776/replay_summary.json) concordent sur cinq cas déterministes. Les trois réponses et deux abstentions attestent la reproductibilité logicielle uniquement.
- RCS-93. [Nouvelle mesure](../evidence/rcs68/ac98776/load_ac.json) par `python scripts/demo_platform_load.py` sur SQLite. Quarante réponses conformes. P95 de 0,952 ms à un client et de 4,941 ms à cinq clients. Essai court sans inférence.
- RCS-73. La [preuve C3](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/blob/ac98776d1ca1059e1c05b645a7b9dc45395b8d17/docs/03_preuve_technique.md) documente la baisse des faux négatifs de 57 à 0 sur 64 anomalies synthétiques entre 20 et 250 mises à jour. Cette comparaison historique ne remplace ni le gel préalable ni des essais sur équipements réels.


## 17/12/2026 — recette distante finale de l'application Render

Déploiement dep-dci0qkutlv9c73cp6lpg, commit ac98776d1ca1059e1c05b645a7b9dc45395b8d17, résultat enregistré à 2026-12-17T16:30:34.863011154Z UTC. [Rapport JSON](../evidence/rcs68/render_ac98776_remote_roles.json) extrait du journal Render. Les neuf rôles obtiennent PASS, soit 9/9. La recette vérifie les accès, préférences PostgreSQL (réécriture de la même valeur), droits et révocation après déconnexion. Les logs attestent également la configuration email, Google et l'initiation OAuth, sans prouver une inscription réelle. L'accueil sans clé avait déjà été contrôlé. Les modèles CPU ont généré deux réponses de démarrage ; cela ne valide pas leur pertinence métier ni la panne/reprise Ollama. Azure conserve l'ancienne page ; la CI/CD opt-in reste désactivée. Le §9 de RCS-91 compte 3/5 accords (arbitrage délégué par Gémima, Ayoub, Aminata), avis Omar et Elias attendus. La PR #56 est encore Draft, 39/39 workflows sur c69999a. Présentation Render possible avec données fictives ; NO-GO clinique et essai Ollama encore ND.


## Archive de coordination issue de main — relevé antérieur du 17/12

Ce relevé est historique ; les décisions et preuves plus récentes du présent document prévalent.

### Relevé historique de coordination

Ce relevé décrit un état antérieur. La refonte Omar #86 est fusionnée dans `dev/governance-integration` (b2ef92a), #85 fermée sans fusion sur décision de coordination, React différé. Le candidat applicatif `a06b96f18c8dd14d33ecc0a2430e0c2bd089e83d` est en préproduction Render (déploiement `dep-dchj3tqvcj2c73c5rg1g`, healthz alive). Le commit documentaire `8c24b47282eba407702076e2a888687960bb7a7e` avait 61/61 check-runs réussis. Les migrations v8.1/v9/v10 ont été exécutées sur Neon avec instantané et restauration isolée contrôlés (16 tables, 79 colonnes, 24 lignes historiques), voir [procédure et preuve](100_rcs_migrations_v9_v10_procedure.md). Ce n'est pas une adoption du POC V2 ni une preuve de recette humaine distante de neuf profils. Lia : CI synthétique, actifs locaux et moteur réel à vérifier sur Render.

#82 est fusionnée dans dev/platform-monitoring (`3666773701df5e5d0dcf788f1f65fa2bdd4fe26b`) après revue documentaire de coordination; aucune ratification implicite. RCS-23/26/27 terminés par coordination sur leur périmètre documentaire/faisabilité, 49/95 Jira terminés à ce relevé. OneDrive consolidé le 17/12 et mis à jour en ligne par Gémima (confirmation de la coordinatrice). Aminata doit compléter les documents existants, sans inventer de preuves ni dupliquer le dossier.

**Décision de pilotage :** Azure cible à réaliser pour les modèles et capacités, Render+Neon repli stable. Azure for Students annoncé par Ayoub ; aucun solde, quota, coût ni instance miroir réellement vérifiés ici. La cible ne vaut pas accord pour dépense, exposition publique d'Ollama, inférence live ni production clinique. Conserver les portes RCS-91 à 95 ; autorisation et preuves distinctes. #53 reste soumise à la protection de main et à l'approbation indépendante du HEAD intégré. Le dossier de clôture est préparatoire, pas un GO de production.


## 11. Actualisation de convergence et audit du paquet — 17/12/2026, 23 h

Cette section complète les instantanés historiques (§1–10). Elle décrit l'état observé sur la branche `dev/platform-monitoring`, HEAD `4f120e6ffdc941b07e0aa72da54084ede10b9969`, candidat de la PR #91. Elle ne remplace pas une validation finale des cinq membres.

### Convergence et CI

- La PR [#91](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/91) est ouverte et en Draft, base `main`, HEAD ci-dessus ; 23 commits, 20 fichiers modifiés. Elle n'est pas fusionnée.
- Les workflows associés à ce HEAD ont été relus : **33/33 terminés avec conclusion success** au relevé. Il s'agit de contrôles automatisés du dépôt ; cela ne vaut pas revue humaine, recette métier complète, validation scientifique ou autorisation de production.
- La convergence conserve les 20 fichiers candidats et les archives historiques ; aucun force push n'est signalé.

### Audit du ZIP de soutenance

Archive : `livrables/RoboCare_Soutenance.zip`, blob Git `50d4b3a9051fa3f53908289d014e77cd5765e27e`, 79 962 octets.

Contrôles consignés dans Jira le 17/12 :
- Test CRC et lecture de l'archive : 16 entrées non chiffrées, sans chemin suspect dans les noms.
- Les 12 fichiers d'audit et de preuve comparés correspondent octet pour octet aux blobs de la branche.
- Le PDF est extractible et le DOCX est lisible comme archive XML.
- Une recherche ciblée de motifs de secrets usuels dans les textes extraits n'a rien trouvé. **Ce n'est pas un audit exhaustif** de toutes les données personnelles, métadonnées, médias ou secrets possibles.
- Le ZIP ne contient ni PPTX ni vidéo de soutenance.
- Les deux fichiers `replay_summary` et `rcs61_baseline_mono_summary` sont identiques : ils ne constituent pas deux preuves indépendantes.
- La provenance des quatre rendus visuels reste à documenter.

### État opérationnel à présenter sans extrapolation

- **Render :** la recette HTTPS du 17/12 sur le déploiement `dep-dci0qkutlv9c73cp6lpg`, commit applicatif `ac98776d1ca1059e1c05b645a7b9dc45395b8d17`, rapporte 9/9 rôles PASS. Elle couvre accès, préférences PostgreSQL, droits et révocation après déconnexion. Elle ne démontre ni l'acceptation collective, ni la reprise Ollama, ni une validation clinique.
- **Azure :** un déploiement du socle applicatif a été rapporté réussi le 17/12 (ACR image identifiée par digest, révision Container Apps Healthy et `/healthz=alive`). Cela prouve le démarrage et la disponibilité HTTP du socle observé, pas la recette authentifiée des neuf profils, l'activation d'un LLM Azure ou une inférence réelle sur Azure. La CI/CD opt-in reste désactivée selon le relevé.
- **RCS-91 :** cinq avis sur cinq sont désormais favorables sous conditions pour le parcours A local CPU, avec parcours C comme repli si une porte manque. Ces avis ne sont pas un GO de déploiement, de dépense, d'inférence live Azure ou de production clinique. Le parcours B GPU distant reste non autorisé.
- **Science et IA :** les essais CPU locaux, résultats J1/J2 et mesures de charge doivent rester attachés à leur commit, jeu, modèle et périmètre exacts. Les essais ponctuels d'un cas par modèle, les clients simulés, les fixtures et les mesures API sans génération ne permettent pas de conclure à une qualité générale, une performance clinique ou un gain FinOps complet. Les cas TP04 ne sont pas déclarés gelés.
- **Décision de démonstration :** privilégier une démonstration contrôlée sur données fictives, avec captures et scénario de repli préparés après répétition. Si un modèle ou une fonction n'est pas disponible, le dire explicitement et montrer une preuve enregistrée ; ne pas maquiller une simulation en inférence live.

### Actions de clôture restantes

1. Obtenir et archiver la provenance des quatre rendus visuels, puis refaire un contrôle des médias et métadonnées du ZIP.
2. Produire le support de soutenance (PPTX ou format demandé) et, si prévue, une vidéo réelle de démonstration ; ils ne sont pas présents dans le ZIP audité.
3. Dédupliquer ou qualifier explicitement les deux résumés identiques afin qu'ils ne soient pas comptés comme preuves indépendantes.
4. Répéter la démonstration de bout en bout sur la version réellement retenue, avec données fictives, et consigner version, date, étapes, résultat et limites.
5. Obtenir la revue des cinq membres sur les versions finales du rapport, du support et du scénario de démonstration ; archiver les avis et les éventuelles corrections.
6. Synchroniser les versions finales dans l'espace de remise partagé et consigner le lien/version réellement accessible à l'équipe.

**Décision de statut : RCS-68 reste En cours.** Le dossier et le ZIP constituent un candidat de livraison documenté et audité structurellement, mais le support de soutenance, la vidéo éventuelle, la provenance des rendus, la répétition et la revue finale des cinq membres restent à confirmer. Aucune clôture ni fusion de PR n'est demandée par cette actualisation.


## Relevé de coordination — 18/12/2026, avant la soutenance de 15 h 15

- Main vérifié : `e0f2e43135a75ba42587c93e530afb172f210777`, #92 fusionnée ; #91 à zéro commit de retard, mergeable au relevé sur `3dda1db`, 33/33 workflows réussis. Cela ne lève pas les revues requises ni la provenance des rendus.
- Jira : 61 terminés, 16 en revue, 18 en cours sur 95. RCS-30 corrigé et en revue ; RCS-66/74 encore ouverts, RCS-68 en cours.
- RCS-30 : Omar a validé favorablement les cinq corrections métier et l'import bpmn-js de la version examinée (Jira 11132). Les finitions de surveillance, préventif, réception et tracés ont été versionnées dans #90 ; validation finale sur le nouveau HEAD attendue.
- RCS-44 : [recette TP09 50194788188 PASS](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/50194788188), SHA `69785fe41afbeb8fc2151eade8dea810426c8b43` ; [trois captures UX-04](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/50194788188/artifacts/17181647895) téléchargées, empreintes et contenu vérifiés (consignation 5/6, clôture 6/6 par responsable, technicien mobile 390 px). Recette automatisée locale, pas une recette Azure humaine. Conserver ces captures autorisées avant expiration.
- RCS-91 : 5/5 avis conditionnels. Préparation sur Mac M2 Pro par Ayoub (Jira 11133/11134) : modèles Ollama A/B téléchargés et digests consignés, aucun smoke live. Domaine personnalisé différé après soutenance (compatibilité gateway à traiter hors gel).
- Blocage opérationnel : Elias doit statuer sur la sortie Draft de #56, les SLO (dont RTO <= 60 s) et l'écart HTTP standard-library/FastAPI ; Omar doit consigner l'accord écrit de campagne RCS-93 sur l'hôte d'Ayoub. Vérifier droits, config et isolation avant toute exécution. Ne pas confondre passage Ready for review, approbation, autorisation live et fusion. Ordre envisagé : smoke RCS-92, exercice RCS-94, puis paliers RCS-93 si autorisés et contrôle de reprise réussi.
- ZIP `livrables/RoboCare_Soutenance.zip` inchangé (blob `50d4b3a9051fa3f53908289d014e77cd5765e27e`) ; archive historique, pas de PPTX ni vidéo, provenance des 4 rendus à compléter par les producteurs. Les nouveaux résultats ne figurent pas dans ce ZIP ; ne pas le présenter comme paquet final actualisé. Omar et l'équipe gardent la charge du rapport et support final.

**Décision de présentation :** conserver Azure SaaS académique et Render en repli ; aucun changement d'infrastructure ni domaine avant soutenance. Sur les essais non exécutés : montrer les preuves historiques ou le mode démo en l'annonçant ; aucune revendication de GO scientifique, LLM actif Azure ou usage clinique. Ce relevé ne remplace ni les signatures restantes, ni les preuves d'exécution.
