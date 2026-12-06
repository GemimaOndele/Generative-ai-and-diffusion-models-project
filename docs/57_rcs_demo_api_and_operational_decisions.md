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


## Refonte professionnelle — incrément du 06/12/2026 (RCS-54, RCS-66, RCS-91, RCS-94)

Exigences reprises du message de Gémima et du complément « Poursuivi dans Work ». Le prototype #65 et GitHub Pages restent distincts. Cet incrément ne finalise pas le produit.

### Réalisé dans le code

- Un module visible à la fois, navigation latérale et historique de navigation interne ; adaptations mobiles. Les attributs `hidden` restent réservés aux permissions et états existants, la sélection de page ne confère aucun droit.
- Assistant flottant dans le module équipements pour les métiers techniques déjà autorisés, mention explicite « règles, sans LLM », fermeture et nettoyage à la déconnexion.
- Demande de compte avec pseudonyme, mot de passe haché PBKDF2 et rôle demandé parmi les métiers invitables. Aucun compte actif avant approbation par `it_admin`. Refus de la demande de droits administrateur/fournisseur ; décisions séparées, journalisées, limites de volume et de tentatives. Aucun nouveau rôle. Pas d'envoi d'email ni récupération de mot de passe simulée.
- KPI métiers non disponibles affichés ND, sans budget, MTTR, MTBF ou disponibilité clinique inventés. P99 ajouté aux mesures HTTP existantes ; fenêtre bornée à 100 appels instrumentés, remise à zéro au redémarrage, pas une disponibilité mensuelle ni une latence capteur.
- Lecteurs externes YouTube suspendus dans la bibliothèque tant que contenu/narration non vérifiés. Médias natifs et attributions conservés ; CT sans audio à la source, autres pistes non certifiées comme exclusivement bruit machine.
- Correction des tests SQLite Windows : les connexions ouvertes par les tests étaient laissées ouvertes par le gestionnaire transactionnel SQLite. Le code de stockage les fermait déjà ; aucune migration de données.

### Vérifications locales constatées

- `python -m unittest discover -s tests -p test_rcs_demo_api.py` : 23 tests PASS, dont absence de connexion avant approbation, refus de décision Finance, refus d'escalade et absence de hachages dans les réponses.
- `python -m unittest discover -s tests -p test_rcs_demo_persistence.py` : 4 tests PASS après correction des tests Windows.
- Syntaxe JS des trois fichiers UI et compilation Python vérifiées.
- `scripts/professional_navigation_recipe.py` : Chromium local, compte synthétique admin puis Finance, 1440×1000 et 390×844, module unique, historique, assistant, révocation visuelle, permissions et absence de débordement horizontal PASS. Captures dans artifacts/professional-navigation. Recette automatisée, aucune validation humaine indépendante ni connexion administrateur distante revendiquée.

### Limites et critères de finalisation encore ouverts

| Exigence | État vérifié / travail restant |
| --- | --- |
| Persistance gratuite | Le lanceur Render utilise TemporaryDirectory et SQLite locale ; comptes, demandes, sessions et événements perdus au redémarrage/redéploiement/mise en veille. Aucune persistance durable raccordée. Ne pas saisir de données réelles. |
| Connexion sans clé partagée | Passerelle conservée tant qu'une authentification publique durcie, la récupération et le stockage durable ne sont pas vérifiés. Aucune suppression de protection pour embellir le login. |
| Chaîne métier complète | Deux dossiers synthétiques fixes : incident → qualification technicien → validation responsable → intervention ; remplacement → responsable → finance → achats → devis fournisseur. Le tri manipulateur obligatoire, création de multiples tickets, commande, réception et clôture financière restent à développer et tester. Aucun achat réel. |
| KPI métier | Budget, dépenses, disponibilité, MTBF/MTTR, livraison : ND, absence de sources raccordées et de périodes de référence. |
| Observabilité / développeur | Module technique selon les droits existants admin/responsable ; aucun dixième rôle. LLM, tokens, dérive, coût réel et énergie distante : ND. |
| Médias | Pas de nouvelle vidéo revendiquée comme vérifiée. Bibliothèque native documentaire distincte de télémétrie hospitalière. |
| Admin distant | Compte manipulateur confirmé seulement par le contexte utilisateur. Recette admin distante nécessite session autorisée ou identifiants privés disponibles ; ne pas les demander dans le chat. |
| Prototype #65 | Non modifié par cet incrément ; état final à contrôler séparément. |
| Production | Render Free reste une préproduction de démonstration ; pas de GO clinique ni application Play Store livrée. |

Référence primaire vérifiée le 06/12/2026 : https://render.com/docs/free — système de fichiers éphémère, pas de disque persistant Free, PostgreSQL gratuit expirant à 30 jours. Aucun service créé, aucune dépense autorisée par cet incrément. Healthpredict-AI ne doit subir aucune mutation.
