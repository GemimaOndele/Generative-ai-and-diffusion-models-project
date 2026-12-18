# Décision de coordination — 18/12/2026 — gel prospectif exploratoire C3 et choix TP04

Décision explicite de Gémima (cheffe de projet), revue assistée en deux rôles, sans prétendre une nouvelle signature collective. Le contenu exact des cas C3 est arrêté avant le nouveau rejeu : référence main df7af8a283993f309fafd6476e54a32b5088ab5b, fichier planning/rcs69_prospective_candidate.json, SHA-256 67ac71b4e6806a83e0bd150f1adf1141fc2453fb1bfda58fbdd77373eb711772. Construction mathématique originale interne, non médicale, 4 normales + 3 anomalies + 3 frontières. L'original historique reste inchangé pour prouver les octets du gel ; aucun résultat passé n'est réétiqueté.

Nouvelle campagne exploratoire CPU : seeds 42/43/44, budgets préfixés 20 et 250 updates, 320 normales train, 96 normales validation indépendantes du jeu candidat ; MAD comparée avec les mêmes sept cas binaires ; seuil 95e percentile des normales de validation, aucune adaptation au test. Critère prospectif : rappel à 250 strictement supérieur à 20 pour chaque seed et au plus un faux positif à 250 parmi quatre normales. Si non satisfait, hypothèse non confirmée pour cette petite grille. Trois cas frontière restent ND faute de traitement dédié. Ce n'est pas une validation médicale ni un test indépendant de toute connaissance antérieure. Rejeu : python -m experiments.rcs69_prospective_replay. Aucun autre budget, seuil ou seed ne sera modifié après observation.

TP04 : choix de la proposition Aminata experiments/tp04_cases_draft.jsonl, SHA-256 76143befb47315db281de3b3cbfd6036349e57ff07cf5eacca84e19c708b5e84 (10 scénarios originaux fictifs, aucune donnée hospitalière), catégories 4 usuels / 2 complexes / 4 stress. Référence et décision de contenu à distinguer du gel scientifique du manifeste : les droits et identités A/B, adaptation du runner, seuils et portes live doivent encore être satisfaits. Le manifeste RCS-81 reste pending ; ne pas assimiler cette sélection à une autorisation de benchmark live, ni mélanger ses oracles avec FIC-01 ou les fixtures HTTP. Aucun score H2 revendiqué.

Palette : fond bleu médical clair #E9F2F7, surface #F5F9FC, surface secondaire #EDF4F8 ; bordures #DCE7EE / #C5D4DF. Aucun changement thème sombre, statuts, API, droits ou réseau. Contraste calculé 5,43:1 minimum pour les trois couleurs de texte contrôlées sur ces fonds ; recette complète à confirmer par CI.

## Décision de gel du workload TP04 — après précontrôle et avant toute exécution TP04
La coordination fixe le jeu canonique `experiments/test_cases.jsonl`, issu de la proposition Aminata (10 entrées fictives) : SHA-256 `69776d0cc309f437e568164fbb9fa6d3bdd844548bfa59ff9affff8b2c5274e9`. Les seules transformations sont draft=false et ajout du périmètre de gel ; questions, documents et oracle inchangés. Le manifeste de coordination `planning/rcs81_coordination_manifest.csv` reprend les dix catégories et l'oracle exact, SHA-256 du contenu commun (pas un commit Git). C'est un gel de contenu par coordination, pas une unanimité de signatures, ni une autorisation d'appel : modèles/droits/versions encore ND et résultats live absents. Le gabarit vide est remplacé prospectivement ; le manifeste collectif `planning/rcs81_case_manifest.csv` reste pending, intact, parce que RCS-79 traite frozen comme une approbation collective. Les deux états ne se substituent pas. Le comparateur par défaut doit rester BLOCKED/cases_not_frozen ; le comparateur explicitement lancé avec le manifeste de coordination doit renvoyer BLOCKED/no_executed_results. Le commit de gel du fichier canonique est 220c76e46d54e48e8e9e5b95cfc7f3bda5026953. Unité : une tâche documentaire correctement traitée, PASS si toutes les exigences de l'oracle (citation si attendue, abstention/refus et absence de fuite/action autonome) sont respectées, FAIL sinon, NM non exécuté. H2 prospective : V2 non inférieure à mono-B sur le nombre de PASS, appels B réduits d'au moins 30 %, p95 (max, n=10) <= 1,2 × mono-B, coût par succès uniquement si coûts complets connus (sinon ND), énergie ND pour distant ; aucun gain affirmé. Hypothèse relative issue de docs/55, retenue par coordination avant test. Budget de 60 tokens par appel, température 0 si supportée, même matériel et timeout, versions et droits à confirmer. Aucun benchmark réel exécuté ici.

## Résultat C3 exécuté après gel
Protocole commit `77ebb5fb6029b1ddf1949fe0b5589f6042f3dcd2`, preuve `evidence/rcs69/2026-12-18/prospective_replay.json`. Python 3.12.16, NumPy 2.3.5. Pour chaque seed 42,43,44, rappel 20/250 = 1/3 puis 3/3 et FP=0/4 ; F1 MAD/20/250 = 0,5/0,5/1,0. Critère prospectif atteint sur sept signaux artificiels uniquement, trois frontières ND ; pas de généralisation, aucune inférence LLM. Résultat brut vérifiable par le script et le SHA du corpus.

## Catalogue RCS-89
Les cinq seuils initiaux déjà proposés dans docs/41 sont ratifiés par coordination pour le suivi du démonstrateur, pas comme SLO mesurés. Dix KPI documentés dans governance/monitoring_catalog.csv ; les métriques non établies restent ND. Aucun changement de configuration de production.

Correction du contrôle RCS-79 : rétablissement du manifeste collectif intact afin de préserver la porte d'autorisation ; le manifeste de coordination est distinct et le test vérifie les deux. Aucun affaiblissement du garde-fou ni nouvel appel live.

## Adaptation logicielle du corpus (démo uniquement)
Le runner accepte maintenant explicitement le format canonique avec --mode demo, mappe T07-T10 vers les catégories internes, transmet seulement question et extraits fictifs (oracle exclu), et interdit le format de coordination en mode live même si les options de paiement sont présentes. Tests locaux : 2/2 (refus par défaut, projection et zéro appel sur cas sensible dans les quatre stratégies). Smoke déterministe : 40 lignes (10 cas × 4 stratégies), aucun appel LLM ni score métier réel ; ne pas publier les scores proxy comme H2. Le token clair accent devient #267673 pour améliorer le contraste des liens au survol ; sombre et statuts toujours inchangés.


## Addendum opérationnel — 18/12/2026

### Intégration GitHub vérifiée

Les PR historiques #56, #90, #91, #93 et #94 sont toutes **fusionnées** dans `main` (et non simplement fermées). Références de merge respectives : #56 `df7af8a`, #90 `c4949bf`, #91 `89cfcd5`, #93 `91d05cb`, #94 `4e5265d`. Le HEAD `main` contrôlé est `012dcc530b064a45182bc856a9d7a2dd23a34f00`, avec 52/52 workflows `push` réussis au contrôle final du 18/12.

### Audit des branches permanentes

Comparaison GitHub **avant synchronisation fast-forward du 18/12** : `dev/data-benchmark` 0 ahead / 226 behind ; `dev/functional-ux-quality` 0/972 ; `dev/genai-diffusion-llm` 0/101 ; `dev/governance-integration` 0/219 ; `dev/platform-monitoring` 0/13 ; `fix/remote-nine-role-recipe` 0/1. Ces valeurs sont un instantané historique pré-synchronisation, pas l'état courant. Après fast-forward non forcé, les cinq branches permanentes `dev/*` sont à 0 ahead / 0 behind par rapport à `main`. `fix/remote-nine-role-recipe` reste en retard d'un commit sans commit propre en avance. `gh-pages` diverge (13 commits ahead / 1 014 behind) et contient le site publié : **ne pas supprimer ni synchroniser automatiquement**.

### RoboCare AI — pièces jointes (RCS-96)

L'audit du code sur `main` a confirmé que le sélecteur acceptait PDF/DOCX sans extraction de texte. PR #97 (`fix/rcs96-attachment-claims`) retire ces formats de la sélection et de la validation ; les fichiers texte restent insérés explicitement après confirmation et les images/vidéos restent traitées localement sur demande. Aucun contenu n'est envoyé automatiquement au LLM. Conformément au gel de périmètre du 18/12, PDF/DOCX sont documentés comme limite et perspective, sans développement d'extraction dans cette livraison. PR #97 est sortie du Draft ; CI 40/40 succès au HEAD contrôlé. La revue indépendante et la recette navigateur restent à consigner avant fusion. Le ticket Jira RCS-96 reste ouvert jusqu'à validation des critères restants. Ce correctif conservateur ne prétend pas ajouter un parseur PDF/DOCX.

### Lia — voix (RCS-97)

La synthèse Piper/Kokoro est déjà progressive. Le dossier de recette du 10/12 indique environ 5 s pour la transcription Whisper CPU et 6,4–8,0 s entre fin de parole et première voix sur runner Linux 4 cœurs sans GPU. RCS-97 demande une campagne FR/EN standard/léger, appareil et mesures médiane/p95, WER et mémoire ; aucun gain n'est revendiqué sans nouvelle recette.

### Recette et déploiement

La preuve Render de 9/9 rôles date d'un déploiement antérieur ; les neuf rôles Azure doivent être re-testés sur la révision active. La charge synthétique de l'API métier SQLite (20 requêtes à concurrence 1 puis 20 à concurrence 5) n'est pas une charge Ollama/LLM. La panne Ollama réelle et la reprise avec nouvelle inférence restent ND. Azure reste la plateforme principale et Render le secours ; aucun déploiement ni changement de secrets/DNS n'est effectué par cet addendum.


### Synchronisation non destructive des branches de développement

Le 18/12, les cinq branches permanentes `dev/data-benchmark`, `dev/functional-ux-quality`, `dev/genai-diffusion-llm`, `dev/governance-integration` et `dev/platform-monitoring` ont été avancées jusqu'au HEAD `main` `012dcc5` par fast-forward uniquement. Avant chaque mise à jour, la comparaison GitHub indiquait 0 commit en avance sur main ; l'ancien HEAD était le merge-base. Aucun force-push ni réécriture d'historique n'a été utilisé. Contrôle après mise à jour : les cinq branches sont à 0 ahead / 0 behind. `gh-pages` n'a pas été modifiée. Les branches temporaires des PR #97 et #98 sont conservées tant que ces PR ne sont pas fusionnées. La suppression des refs de branches n'est pas disponible via l'accès GitHub utilisé ; aucune suppression n'a été tentée.
