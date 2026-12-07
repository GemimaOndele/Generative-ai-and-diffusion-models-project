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


## Passation de l'incrément mobile — RCS-54, RCS-66, RCS-91, RCS-94 et RCS-95

- Dans la préproduction privée, Médecin, Sage-femme et Manipulateur peuvent ouvrir un ticket avec une image de test facultative. Le navigateur propose la caméra compatible ou la sélection d'un fichier. Il réduit l'image à 480 px maximum par côté. Le serveur valide et normalise le PNG, élimine les métadonnées et stocke la pièce avec le ticket. Utiliser uniquement des images de test autorisées, sans personne ni identifiant visible.
- L'auteur et le manipulateur peuvent consulter l'image au tri. Le technicien et le responsable la voient après transmission, selon le service et l'état du dossier. Les comptes Finance, Achats, Fournisseur et Administrateur n'ont pas accès aux pièces par leur rôle.
- Le manipulateur clôture le contrôle de premier niveau avec confirmation ou transmet le dossier. Le technicien et le responsable poursuivent la qualification et la validation. Le parcours de remplacement jusqu'à réception est simulé et audité. Aucune commande physique n'est envoyée.
- Recette Chromium à 390 px : image synthétique téléversée par le médecin, lue par le manipulateur puis par le technicien. Les tests SQLite vérifient la reprise et les refus d'accès. La sélection simulée d'un fichier ne vérifie pas l'ouverture d'une caméra physique sur iOS ou Android.
- KPI prioritaire : délai de la machine à la réception par l'équipe, affiché ND faute de flux et de notifications instrumentés. Les percentiles HTTP sont mesurés sur la fenêtre applicative. Aucun délai d'alerte clinique n'est déduit du rejeu.
- Pour démontrer le raccordement Multi-LLM local, démarrer Ollama sur la boucle locale et configurer RCS_OLLAMA_ENABLED=yes ainsi que deux identifiants distincts RCS_OLLAMA_MODEL_A/B installés. Les reformulations sont séparées des constats calculés. Le routage/repli a été testé avec un transport simulé. La preuve CPU TP08 reste partagée dans docs/66_rcs92_http_cpu_integration.md et ne valide pas l'intégration du chatbot sur Render.
- La version Render Free reste une préproduction de démonstration. La mise en veille, le redémarrage ou le redéploiement peuvent effacer tickets, pièces et sessions. Le dossier SQLite local du lanceur peut conserver tickets, pièces et audit. L'authentification publique sans clé, le stockage durable distant, l'exploitation LLM distante, les notifications réelles et la validation en établissement restent à traiter.
- Le prototype GitHub Pages (#65) reste un support visuel séparé de l'application serveur (#53), avec comptes fictifs et scénarios simulés. Il ne collecte pas les photos de l'application.


## Console de supervision — revue visuelle RCS-38 / RCS-54

La préproduction utilise une palette sombre pour les espaces métier et ses écrans de connexion. Sur grand écran, la vidéo ou la photo documentaire est alignée avec le tracé du rejeu. Sur mobile, le signal précède le média. Le journal des huit points est disponible sous les panneaux, sur demande. Le repère de position et le tracé restent indépendants de la lecture vidéo.

Les huit photos de famille et les trois vidéos embarquées conservent leurs références documentaires et droits. Pour la vidéo du fantôme IRM, la forme d'onde suit la piste effectivement lue par le navigateur après activation. Elle ne représente pas un capteur du parc. Les deux extraits MIMII d'un ventilateur industriel restent accessibles depuis la console aux métiers techniques, avec leur provenance. Les familles sans média sonore vérifié l'indiquent. Aucune nouvelle vidéo ni piste non vérifiée n'a été importée.

La console affiche séparément l'indice pédagogique, le délai HTTP observé et la latence capteur indisponible. Le formatage du journal est en UTC. Les mesures de rejeu ne constituent ni une alerte en direct ni une validation hospitalière.

La recette Chromium contrôle la mise en colonnes, l'empilement à 390 px, la lecture vidéo avec forme d'onde, la progression du rejeu sans interruption du lecteur et les accès par rôle. Les captures supervision-desktop.png et supervision-mobile.png se trouvent dans artifacts/professional-navigation.


## RoboCare AI et sons de rejeu — RCS-38 / RCS-54 / RCS-92

- Mode guidé sur Render lorsque les deux modèles ne sont pas configurés. En local, le chat accepte une question libre et transmet au plus les deux échanges précédents au moteur Ollama sur la boucle locale. Il n'exécute aucune action. Utiliser uniquement des cas fictifs sans donnée personnelle. Lancer Ollama en mode local sans cloud, puis renseigner RCS_OLLAMA_ENABLED=yes, RCS_OLLAMA_MODEL_A/B. Le modèle A traite les questions simples et B traite les tendances et les relances. Les faits calculés sont conservés si le moteur ne répond pas. Aucune prévision à plusieurs jours ou mois n'est mesurée.
- La CI CPU utilise les deux poids épinglés du projet à travers un adaptateur local de recette. Cet adaptateur n'est pas le runtime Ollama et n'est pas déployé. Les preuves conservent les temps, les empreintes et le nombre de tokens, sans texte généré ni donnée patient.
- La grille expose les états du rejeu des seuls équipements visibles par le rôle. Les sons de simulation sont désactivés tant que l'utilisateur n'a pas choisi de les activer. Orange, rouge, gris et retour au vert ont des motifs distincts lors d'une transition du même équipement. Une actualisation du même point ne rejoue pas le son. Cette fonction ne distribue pas de notification institutionnelle. Alerte machine réelle, haute disponibilité et latence machine-équipe restent à instrumenter et à valider avant un pilote.


## Passation TP09 — parcours par compte, voix, dossiers et indicateurs

- La page `/connexion` ouvre l'authentification sans clé commune pour un compte nommé. Les écrans accessibles avant connexion se limitent au formulaire, aux ressources de son affichage et aux opérations d'inscription contrôlées. La session reçoit le cookie sécurisé seulement après validation du mot de passe. Les dossiers exigent aussi le jeton et le rôle. Les demandes de compte restent soumises à validation administrative ou invitation. Récupération du mot de passe et identité institutionnelle restent à finaliser.
- Le tableau de bord affiche les dossiers par état sous forme de barres, à partir de la vue du compte. L'administrateur dispose d'une répartition transverse dédupliquée, sans le texte des observations. Le délai machine → équipe reste indiqué ND. Les coûts, dépenses et délais d'approvisionnement non raccordés restent ND.
- Un signalement accepte une photo, une observation et un extrait TXT/LOG. L'extrait transmis est du texte UTF-8 limité à 2 500 caractères. L'auteur et le manipulateur peuvent consulter le dossier, puis le technicien accède à la pièce après le tri selon les droits. Les données envoyées pour un test ne sont jamais versées automatiquement dans un entraînement. Le périmètre et les droits en vue d'un corpus d'apprentissage exigent une revue séparée.
- RoboCare AI peut lire une réponse via une voix locale du navigateur. La dictée française/anglaise est proposée avec le chat libre et nécessite un navigateur et un pack de reconnaissance locale compatibles. La transcription remplit le champ, puis l'utilisateur valide l'envoi. La saisie au clavier reste disponible avec le moteur configuré. Render garde le mode guidé sans moteur distant. Les deux générations de CI sur CPU ne constituent pas une validation des usages réels.
- Le volume des sons du rejeu est réglable. Des exemples orange, rouge, gris, vert peuvent être écoutés volontairement. Les encadrés rouge et orange ont une animation limitée, désactivée avec la préférence de mouvement réduit. Le niveau acoustique dépend du navigateur et du volume du matériel. Aucune sirène ni notification d'urgence en situation réelle.
- Inventaire de démonstration : photos de familles et trois vidéos documentaires embarquées selon leurs attributions, dont la piste native du fantôme IRM. MIMII est industriel et séparé des machines médicales. Le jeu AI4I est un proxy synthétique industriel. Les flux temporels et états affichés sont rejoués. Sources autorisées et fiches de données restent dans le catalogue et la bibliothèque de passation.
- Les historiques reçus conservent les jalons TP09 déjà documentés : dimensionnement explicite des hypothèses, mesure par paliers sur un workload autorisé, observation de la qualité, de la latence et du coût, et vérification avant/après sans extrapoler le benchmark de stockage. Le stockage distant PostgreSQL, la disponibilité opérationnelle, le LLM en ligne et la validation hospitalière exigent des infrastructures et des données autorisées.

## Organisation des écrans opérationnels TP09

- Les graphiques de répartition et de charge calculent les valeurs à partir des dossiers visibles et de leurs états serveur. L'administration présente l'annuaire, l'état des comptes, les sessions par métier et un journal tabulaire. Les agrégats d'administration excluent les montants des devis.
- Le fournisseur affecté saisit le prix du devis en euros. L'application conserve ses centimes avec la transition et le journal dans la même transaction SQLite. Finance peut lire les devis et les commandes de son périmètre. Achats et le fournisseur affecté suivent leurs dossiers avec les droits habituels. Le graphique des montants compte les saisies présentes. Les paiements et dépenses comptables restent ND.
- Le parc se rafraîchit toutes les trois secondes au premier plan sur les données du rejeu. Les changements sont détectés sur le parc visible. Lors d'un changement simultané, le son correspond à l'état le plus prioritaire. L'activation audio initiale relève du choix de l'utilisateur et des règles du navigateur. Les interfaces industrielles SiteWise Monitor et GE Vernova APM ont servi de références pour la présentation du parc, de son historique et des états d'alerte.
- Le compositeur RoboCare AI est disponible après connexion pour chaque rôle. Les métiers sans droits machine reçoivent uniquement un contexte d'aide à la navigation. Les autres restent limités à leurs équipements autorisés. Le moteur serveur Ollama est optionnel. Chromium peut aussi utiliser Gemini Nano sur l'appareil après activation, si l'API Prompt et la langue sont disponibles. La lecture et la dictée utilisent les ressources locales du navigateur. Aucun moteur commercial ni permission d'opération supplémentaire n'est requis par le menu de navigation.
- L'accueil lance un extrait documentaire muet de 4,52 s et garde l'image fixe ensuite. La préférence de mouvement réduit désactive la lecture. Source SPDarchive, CC0, fichier original SHA-1 a64ee4674c58deb21d0061841054f580dbcb56b9. Extrait encodé WebM VP9, SHA-256 8e937a44502bb133c320f2657197d2ec7a91fce49c293e8805394146384e6c1b. [Fiche Commons](https://commons.wikimedia.org/wiki/File:Arthrex_Arthroscopic_Shaver_Handpiece_switch_removal_%26_installation.webm)
- Le manifeste web et les icônes préparent l'installation via un navigateur compatible en mode autonome. Le client ne met pas en cache de données privées hors connexion. La diffusion dans un magasin d'applications, la recette sur téléphone physique et l'intégration à l'identité institutionnelle nécessitent leur propre validation.

## Conversation serveur et échanges par dossier

- La préproduction embarque LFM2-350M quantifié, exécuté sur CPU avec llama.cpp et lié à la boucle locale. Le script contrôle les empreintes des fichiers avant exécution. Le contrôle de disponibilité du modèle exige une génération effective. Une seule génération est admise à la fois et le navigateur récupère le résultat de manière asynchrone sous la session d'origine. Le démarrage de l'API reste indépendant de celui du modèle. La configuration `RCS_HOSTED_CHAT=off` désactive ce moteur. La licence LFM 1.0 encadre l'usage commercial, qui doit être réexaminé pour un déploiement institutionnel. [Modèle et licence](https://huggingface.co/LiquidAI/LFM2-350M-GGUF)
- Les réponses utilisent le profil et, depuis la supervision, le contexte du rejeu autorisé. Le modèle reçoit le message et au plus un échange précédent sur Render. Une demande explicite peut proposer d'ouvrir un écran ou le formulaire de signalement. Une personne clique sur la proposition puis valide séparément toute création ou transition. Les messages des dossiers et leurs pièces restent hors du contexte du modèle.
- Les échanges suivent les droits et l'état du dossier. Les fils biomédicaux et ceux des achats ont des espaces distincts. Un fournisseur affecté accède à son fil d'achat. Le texte, le métier émetteur et la date sont conservés dans le fichier SQLite de la préproduction. Un hébergeur avec stockage durable peut fournir un répertoire absolu avec `RCS_STATE_PATH`. Le fichier local Render Free et les comptes de préproduction restent temporaires sur le déploiement actuel.

## Mesure de latence à partir des réceptions d'alerte

Un connecteur hospitalier autorisé peut produire un fichier local JSON de schéma `rcs-alert-receipts-v1`. L'intégrateur configure son chemin absolu dans `RCS_PILOT_RECEIPTS_PATH`. L'import est en lecture seule et alimente uniquement les agrégats des tableaux Administrateur IT et Responsable biomédical. L'intégrateur vérifie la provenance et la synchronisation des horloges avant d'activer la source. Une réception correspond au constat côté destinataire, avec la même référence d'événement que la machine. Un envoi ou un aller-retour HTTP ne constitue pas un reçu.

Le fichier contient `schema`, `synchronized_clocks: true` et un tableau `events`. Chaque événement comporte `event_id`, `machine_utc` et `team_received_utc`. Les horodatages UTC se terminent par `Z`. La valeur `null` indique une réception manquante. Les doublons et délais négatifs invalident l'export. Le P95 utilise le rang supérieur des réceptions confirmées. La couverture accompagne le résultat. Sans export, le KPI reste ND. Le raccordement, les historiques de panne et la validation prospective nécessitent une source autorisée en établissement.
