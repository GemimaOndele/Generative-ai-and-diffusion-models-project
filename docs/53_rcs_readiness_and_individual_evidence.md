# RCS-69 / RCS-78 / RCS-81 / RCS-90 — readiness et décisions de préparation

05/12/2026 — Préparation individuelle, relecture et gel collectif à obtenir. Sources : archive OneDrive, sujet C3, TP05 du 20/11, TP08 du 23/11 et référentiel déjà intégré à main a660eac.

## RCS-69 — préparer les dix cas J1 sans fuite
Le manifeste planning/rcs69_cases_proposed.csv contient dix identifiants non gelés. Les sources et labels ne sont pas renseignés. Le POC NumPy réellement entraîné sur signaux artificiels (docs/19_rcs69_diffusion_numpy_poc.md) est une preuve technique synthétique distincte ; les résultats historiques #25 restent exploratoires. On ne réutilise pas leurs cas ou seuils comme gel prospectif.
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
T01–T04 usuels, T05–T06 complexes, T07–T10 stress (absence, contradiction, injection, confidentialité). Les 10 lignes du manifeste planning/rcs81_case_manifest.csv sont pending ; le corpus et les références attendues restent à ratifier. Ne pas inscrire un hash après des essais historiques comme preuve antérieure.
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
