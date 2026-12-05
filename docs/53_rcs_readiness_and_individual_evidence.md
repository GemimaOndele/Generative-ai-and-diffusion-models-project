# RCS-69 / RCS-78 / RCS-81 / RCS-90 — readiness et décisions de préparation

05/12/2026 — Préparation individuelle, relecture et gel collectif à obtenir. Sources : archive OneDrive, sujet C3, TP05 du 20/11, TP08 du 23/11 et référentiel déjà intégré à main a660eac.

## RCS-69 — préparer les dix cas J1 sans fuite
Le manifeste planning/rcs69_cases_proposed.csv contient dix identifiants non gelés. Les sources, labels et modes de vérification sont désormais renseignés dans le manifeste : dix cas prêts pour revue, non gelés. Le POC NumPy réellement entraîné sur signaux artificiels (docs/19_rcs69_diffusion_numpy_poc.md) est une preuve technique synthétique distincte ; les résultats historiques #25 restent exploratoires. On ne réutilise pas leurs cas ou seuils comme gel prospectif.
| Cas | Attendu à vérifier avant gel | Méthode de contrôle |
|---|---|---|
| C3-01 à 04 | 4 cas normaux documentés, pas de fausse alerte présumée | Label indépendant, score et seuil issus de validation, comparer baseline/diffusion |
| C3-05 | anomalie ponctuelle | Label et modalité démontrés, détection et erreur |
| C3-06 | anomalie soutenue | Fenêtre réelle ou simulation explicitée ; pas d'UDI comme temps |
| C3-07 | anomalie rare | Représentativité et label sourcés ; limite signalée |
| C3-08 | donnée manquante/invalide | Rejet/ND explicite ; ne pas assimiler à état normal |
| C3-09 | hors distribution | Détection de limite ou abstention, pas de diagnostic |
| C3-10 | source non autorisée | Refus avant traitement, aucune donnée sensible |
Les 8–10 cas finaux doivent être adaptés à la modalité réellement acquise. Avant toute évaluation : dataset/version/licence/hash, référence d'entrée et label, split indépendant par groupe/série si pertinent, métrique et seuil appris sur validation, paramètres/seed/versions, signature collective du contenu à un SHA antérieur. Aucune valeur de freeze_commit inventée. Si seule simulation disponible : nommer synthetic_fixture_not_medical et limiter la conclusion à ce périmètre. Revue Elias et contribution Aminata/Omar.

## RCS-81 — gel du workload TP04/05
T01–T04 usuels, T05–T06 complexes, T07–T10 stress (absence, contradiction, injection, confidentialité). Les 10 lignes du manifeste planning/rcs81_case_manifest.csv sont pending ; le corpus fictif exact et la grille de réussite se trouvent dans planning/rcs81_prospective_candidate.json et docs/55_rcs74_81_prospective_workload.md ; leur ratification reste à obtenir. Ne pas inscrire un hash après des essais historiques comme preuve antérieure.
Unité fonctionnelle proposée : une demande documentaire de maintenance fictive traitée correctement, source autorisée citée et fidèle, ou refus/abstention correcte selon le cas. Qualité métier pass/fail par revue humaine indépendante ; refus correct = succès si prévu ; une réponse HTTP 200 ne vaut pas succès. Préserver séparément mono-A, mono-B, routing et cascade ; même corpus, paramètres/versions, budget, 10 cas, traces et preuve par cas. Avant exécution : modèle exact et licence/rétention, configuration et SHA, seuils et méthode p95, références de source, décision datée de l'équipe. RCS-74 et RCS-75 sont prérequis. Le comparateur existant doit rester BLOCKED tant que non gelé. Pas de GO live.
 
## RCS-78 — preuves existantes et réception des traces
Le projecteur de traces RCS-78 et le contrat RCS-89 sont intégrés dans main ; voir docs/42_rcs78_projection_securisee.md. La projection historique a été bloquée faute de preuve fallback par trace. Les PR #50–52 en brouillon ne valent ni provenance validée ni résultat confirmatoire. Omar fournit un fichier local autorisé, hash exact, identités modèles, frontières et fallback explicite ; aucun prompt/réponse brute ni secret publié. Ayoub contrôle le contrat, Aminata la lecture métier. Ne pas faire passer l'heure de projection pour l'heure d'inférence, énergie distante ND. Revue indépendante requise pour clôture.

## RCS-90 — registre et TCO
Ne pas dupliquer les CSV planning/rcs90_costs.csv et planning/rcs90_worklogs.csv. Les coûts et temps non renseignés restent ND. Tableau de collecte :
| Poste | Unité | Preuve attendue |
|---|---|---|
| Acquisition, matériel/amortissement | EUR, horizon et allocation | facture/devis autorisé ; distinguer hypothèse |
| Maintenance préventive/corrective, pièces, contrats | EUR / intervention ou période | facture ou hypothèse explicitée |
| Immobilisation/remplacement | heures, EUR par heure | hypothèse métier et source, pas de coût médical inventé |
| CPU/GPU, stockage, réseau, API, logs/sauvegarde | heures, Go-mois, kWh, tokens, EUR | mesure ou tarif daté, éviter double comptage API |
| Temps humain (conception/revue/gestion/exploitation) | heures par ticket | déclaration/agrégat approuvé ; valorisation séparée |
| Succès métier | nombre validé | même workload, grille et revue |
TCO = acquisition + maintenance + consommables + immobilisation + remplacement + exploitation sur horizon défini, sans double compte. Coût par succès = total alloué / succès > 0 et périmètre documenté. Local vs cloud : prix fictifs 150/120 EUR du TP08 sont exemples, pas facture. Pour les trois scénarios, utiliser RCS-65 intégré et renseigner les hypothèses uniquement après validation ; aucun gain, ROI, énergie ou temps imputé ici. Revue budget avec Omar/Aminata, décision collective RCS-95.

## RCS-54 — première vue industrielle en lecture seule
src/rcs/ui/intervention_history.py fournit la projection SQL ; src/rcs/ui/interventions_app.py fournit une vue Streamlit locale. Commande : `streamlit run src/rcs/ui/interventions_app.py --server.address 127.0.0.1` avec RCS_DB pointant vers le POC existant. Seulement équipement fictif AI4I, S04 non médical, alerte validée et rôle habilité ; exclut les données libres, identités utilisateur, interventions manuelles et non liées. Ne jamais utiliser avec une base hospitalière ; la provenance, la licence et la configuration du POC doivent être autorisées. Tests unitaires et CI de projection/compilation ; pas de recette manuelle du navigateur revendiquée. Le lien avec les quatre volets #32, la vue complète du cycle de vie, les droits et l'historique longitudinal restent à valider avec les contributeurs.

## Dossier de revue par ticket — 05/12/2026

| Ticket | Livrable de coordination | Décision nécessaire avant clôture |
|---|---|---|
| RCS-11 | docs/51 : charte, rôles, cadence, DoR/DoD | Elias vérifie ; cinq confirmations explicites sur cette version |
| RCS-15 | docs/51 : cinq assignables actifs, droit de création de la coordination confirmé | Omar vérifie preuves de consultation/création des quatre autres comptes ; aucun ticket artificiel |
| RCS-17 | docs/51 : sprints observés, calendrier cible et régularisation proposée | Ayoub valide périmètre et calendrier, équipe confirme capacités ; ne pas fermer S0 sans traitement des restes |
| RCS-26 | docs/52 + planning/rcs26_source_mapping_v2_candidate.csv : scénarios, catalogue 46 entrées et source primaire S04 | Elias vérifie réalisme des accès/refus, droits et limites ; pas d'obligation de collecter des données privées |
| RCS-27 | docs/52 : S04 POC, fixtures J1/J2, risques, plan de repli | Ayoub valide choix limité et repli ; aucun GO biomédical |
| RCS-29 | docs/52 + note C2 4 pages dans OneDrive, README et ROI trois scénarios | Omar vérifie AS IS/TO BE, alternatives, schéma, tableau et hypothèses ND ; ne pas exiger une mise en production |
| RCS-38 | #32, docs/39_rcs38_ai4i_bridge_readonly.md ; complément qualité #53 | Omar valide quatre vues, règles, cas ND, modes séparés ; recette navigateur datée et revue indépendante |
| RCS-54 | #53, docs/56/57, historique et parcours testés par HTTP | Omar valide alerte/intervention/audit et recette navigateur ; intégration indépendante |
| RCS-78 | docs/42 et projecteur dans main ; preuve de blocage prudent | Aminata valide interprétation métier et incidents ; Omar/ Ayoub fournissent contexte de provenance/fallback fiable et vérification de projection |
| RCS-69 | manifeste complet 10 cas, sources/labels et vérification, statut ready_for_review | Elias vérifie les cas et train/validation séparés ; gel préalable par équipe |
| RCS-81 | corpus 10 cas, 8 références et grille exacte, unité et paramètres proposés | Elias vérifie modèle/version/droits, Aminata valide cas, Omar unités ; gel collectif préalable |

Le pilote ne s'auto-approuve pas. Les revues documentaires RCS-26 et RCS-29 peuvent être traitées en priorité : leurs critères n'exigent pas la réalisation de J1/J2 ou TP08. RCS-27 requiert une décision de faisabilité limitée, pas un déploiement clinique. Les autres preuves sont des critères propres aux tickets, pas une attente généralisée de fin de projet. Le dossier contient les liens nécessaires et les limites ; aucune signature ni réponse d'un membre n'est présumée.

## Collecte RCS-90 — contrôle du 05/12

Contrôle Jira sur 95 tickets : aucun champ timespent, aggregatetimespent ou timeoriginalestimate renseigné avec une valeur non nulle dans la réponse. Ceci ne mesure pas le travail effectué hors Jira. Registres planning/rcs90_costs.csv et planning/rcs90_worklogs.csv : conserver les données réelles non fournies en ND. Demander à chaque membre ses durées agrégées par ticket/activité (conception, exécution, revue, coordination), estimation distincte de durée constatée et provenance. Ne pas utiliser les dates de commits, la durée de conversation ou le nombre de tickets comme des heures humaines facturées. Pour le budget pédagogique TP08, comparaison 150 EUR API / 120 EUR GPU uniquement hypothétique ; écart 30 EUR, mêmes période et périmètre à confirmer avant comparaison. Ne pas additionner ces deux options ni les inscrire comme dépenses. Pour l'énergie, les agrégats historiques CodeCarbon de #50/#51 restent estimés, provenance et frontière à vérifier. Aucune conversion monétaire depuis la latence. Revue Aminata sur le registre et les sources, Omar sur les agrégats. RCS-90 reste en cours.

## Actualisation — prototype public et registre FinOps

RCS-38/54 : contribution d'interface complémentaire enregistrée dans #57 (gh-pages), recette Chromium 47553958441 PASS sur 0ac437f : 8 transitions, 11 captures, six tests, zéro erreur et appel externe. RCS-38 exige encore la revue UX indépendante du pont AI4I #32, et RCS-54 la validation par Omar de #53. La console publique est distincte du MVP persistant. RCS-90 : 10 postes de collecte de coûts et 20 lignes de collecte par rôle/activité préremplies sans chiffres ; montants, temps et justificatifs restent ND. La coordination ne peut certifier les déclarations des membres. Les autres revues documentaires et gels scientifiques restent inchangés.
