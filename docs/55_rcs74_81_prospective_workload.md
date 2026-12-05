# Protocole prospectif TP04/TP05 — RCS-74 et RCS-81

Le fichier `planning/rcs81_prospective_candidate.json` contient 10 cas fictifs complets (4 usuels, 2 complexes, 4 stress), huit références documentaires synthétiques et une grille d'attendus. Ce jeu est distinct des résultats historiques des PR #25/#50–52 : aucune réutilisation rétroactive des scores, aucun gel déclaré, aucune exécution LLM.

## Revue avant campagne
1. Aminata valide les questions, sources, attendus et les règles de réussite/abstention ; Omar vérifie la structure et les unités ; Elias vérifie modèles/configuration et garde-fous.
2. Choisir les modèles autorisés, versions, paramètres, corpus et frontière de traitement ; fixer H2 et plafonds qualité/latence/coût avant mesure. L'équipe ratifie le contenu exact et le commit de référence antérieur à toute exécution de cette campagne.
3. Adapter explicitement le format au runner RCS-77 après vérification des contrats ; ne pas écraser le jeu historique. Reporter les références vérifiées dans le manifeste RCS-81. Tant que pending, le comparateur doit rester BLOCKED.
4. Exécuter mono-A, mono-B, routing et cascade sur mêmes cas ; conserver verdict 1/0/NM, citations, durée, coût connu/ND et trace minimisée. Un refus attendu vaut succès métier uniquement si vérifié. Rapport comparatif et incident : RCS-77/78/79/82/85.
5. Le POC documentaire ne valide ni transfert clinique ni disponibilité d'un service réel. Interdire données patient, secrets, commandes machine et achat autonome.

Les droits réels et l'accord scientifique ne sont pas déduits d'un fichier JSON.
