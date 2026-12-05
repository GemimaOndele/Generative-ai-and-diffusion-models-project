# RoboCare Sentinel — MVP multi-utilisateurs et arbitrages opérationnels

**Version 05/12/2026 — démonstration synthétique, PR #53.** La soutenance est annoncée le 18/12/2026 de 15h15 à 19h30 ; objectif de stabilisation 15/12, durée individuelle à confirmer.

## Parcours local exécutable

Depuis la branche `dev/governance-integration`, Python 3.12, sans dépendance supplémentaire :

```bash
PYTHONPATH=src python -m rcs.demo_api
```

Sous PowerShell : `$env:PYTHONPATH="src"; python -m rcs.demo_api`.
Ouvrir http://127.0.0.1:8765 sur la même machine. Le serveur indique un fichier de jetons temporaires privé hors dépôt ; ouvrir ce fichier localement, copier le jeton du rôle dans le champ de session, ne jamais publier ni partager les jetons. Chaque redémarrage crée un jeu neuf. Fermer le serveur après démonstration ; l'arrêt normal supprime le fichier. Si arrêt brutal, supprimer le répertoire temporaire indiqué. Ne pas exposer ce serveur à Internet ou à un réseau hospitalier.

1. Manipulateur/médecin/sage-femme : signaler DEMO-INCIDENT.
2. Technicien : qualifier ; responsable biomédical : valider ; technicien : enregistrer l'intervention. Vérifier la trace et le refus d'une répétition.
3. Dossier distinct DEMO-REPLACEMENT : responsable biomédical propose/valide techniquement ; finance valide après cette étape ; achats demandent un devis ; fournisseur assigné soumet le devis. Aucune commande ou achat réel.
4. Technicien ou responsable : exécuter le précontrôle de qualité sur trois lignes artificielles (valide, doublon, invalide) ; vérifier les compteurs 1/1/1 et absence de données brutes.
5. Administrateur IT : aucune validation métier ; fournisseur non assigné et service étranger : refus. Les contrôles sont côté serveur, pas seulement dans l'interface.

## Sécurité et limites

Jetons aléatoires éphémères, association à une identité de référence détenue côté serveur, vérification de rôle, périmètre, affectation et état ; refus par défaut ; corps JSON borné sans identité choisie par le client ; loopback uniquement, Host/Origin contrôlés, pas de CORS permissif, en-têtes no-store/CSP, affichage textContent. Aucun jeton dans le code ou les URLs. Le changement de profil dans la démonstration ne représente pas un SSO, les jetons sont réutilisables jusqu'au redémarrage. État en mémoire et audit minimal, pas de stockage persistant ni TLS ; pas de données réelles. Production : IAM institutionnel, TLS, sessions révocables, audit persistant, moindre privilège, isolation, tests de sécurité et homologation.

Le parcours interactif est distinct de la vue SQLite AI4I en lecture seule et du déploiement d'inférence TP08. Ne pas présenter ces tests comme une preuve de performance LLM ni de recette UX de #32.

## Arbitrage opérationnel et validation

La coordination peut prioriser, ordonner les tâches, maintenir le référentiel, et préparer les livrables sans attendre les revues. Priorité P0 proposée : stabiliser MVP local, revue #18/#32, gel prospectif J1/J2 et topologie TP08. Les cinq branches restent protégées ; pas de fusion sans revue indépendante conforme aux règles déjà adoptées. RCS-11 exige cinq accords ; RCS-13 les autoévaluations ; RCS-15 la preuve d'accès individuel. Les 95 tickets Jira ont été créés par le compte de coordination : cela ne démontre pas la capacité de création des quatre autres membres. RCS-17 exige validation du calendrier et périmètre, ne pas inventer disponibilité ni clôture de sprint. Les choix scientifiques et les droits des données sont ratifiés sur pièces. Toute approbation manquante reste explicitement en attente.

## Recette automatisée

`python -m unittest discover -s tests -p test_rcs_demo_api.py -v` et `node --check src/rcs/ui/demo_roles.js`. Les tests API couvrent authentification, refus, isolation, transitions, et requêtes HTTP loopback réelles. La CI valide le code et non une recette visuelle humaine. Les résultats d'exécution sont référencés dans la PR.

## Extension persistante et monitoring TP09 — 05/12

Le mode par défaut reste mémoire. Utiliser `--state-dir` avec un dossier dédié hors Git pour conserver les deux dossiers synthétiques et leur audit lors d'une relance. SQLite dédiée, schéma versionné, transactions BEGIN IMMEDIATE, protection UPDATE/DELETE du journal ; les jetons ne sont pas persistés. Ne pas pointer vers la base V1 ni une base hospitalière. `/healthz` et `/readyz` distinguent processus et stockage workflow ; `/api/monitoring` réservé aux deux rôles de supervision, métriques et traces sans contenu brut, alerte après trois échecs readiness, résolution au rétablissement. Voir [preuves TP09](industrialisation.md#8-incrément-plateforme-et-preuves-exécutées-le-0512). Tests HTTP/persistance/alerte et deux paliers métier réussis, pas de test LLM ni de recette visuelle humaine. Limites initiales de ce document restent valables pour le mode mémoire ; l'audit append-only est un contrôle SQL applicatif, pas une garantie contre un administrateur ayant accès au fichier.
