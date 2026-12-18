# RCS-44 — Wireframes du parcours technicien

> Proposition de wireframes fonctionnels construite à partir des écrans et règles déjà implémentés. Ce document ne propose pas une nouvelle refonte graphique : les écrans existants sont la référence. Les vues ci-dessous sont des schémas de structure et doivent être confrontées aux captures réelles puis validées par le groupe.

## 1. Périmètre et références

Objectif du ticket : rendre lisibles le monitoring, les alertes, les interventions, l'historique et les états d'erreur pour le parcours technicien.

Références fonctionnelles :
- `docs/90_rcs_ux01_audit_dashboard_dossiers.md` : tableau de bord, dossiers, confirmations humaines, historique, états vides et erreurs.
- `docs/91_rcs_ux04_assignation_interventions.md` : assignation nominative, filtre « Assignées à moi », actions du technicien assigné, suivi et clôture.
- `docs/93_rcs_ux03_parc_fiche_equipement.md` : parc, fiche équipement et anomalies issues du rejeu synthétique.
- `docs/98_rcs_refonte_ux_ui.md` : identité visuelle, navigation, responsive, neuf profils et limites de validation.

Les données affichées dans la démonstration sont synthétiques. Les alertes IA restent des propositions ; aucune commande d'équipement n'est déclenchée.

## 2. Rôles et règles UX à préserver

| Rôle | Consultation | Actions |
|---|---|---|
| Technicien assigné | Dossiers qui lui sont assignés, détail, équipement lié, historique autorisé | Qualifier, consigner l'intervention, recommander un remplacement selon l'état et les droits |
| Autre technicien | Dossier visible selon les règles de périmètre | Pas de bouton d'action technique sur un dossier assigné à un collègue |
| Responsable biomédical | Dossiers ouverts non assignés, dossiers en attente de clôture, planning et historique autorisé | Assigner/réassigner, valider la clôture ou réouvrir |
| Administrateur | Vue de lecture selon son périmètre | Pas d'action métier implicite |

Règles transverses :
- Afficher clairement l'environnement et la provenance : Démo, rejeu synthétique, scénario fictif ou donnée mesurée.
- Séparer l'état du dossier, la proposition IA et la décision humaine.
- Toute transition métier sensible passe par une confirmation explicite ; afficher le résultat uniquement après réponse positive du serveur.
- Sur conflit d'état : message compréhensible, aucune écriture, bouton de rechargement.
- Ne jamais afficher une action si le rôle ou l'état ne l'autorise pas.
- FR/EN, navigation clavier, focus visible et adaptation mobile.

## 3. Wireframe A — Espace interventions technicien (écran existant)

Objectif : retrouver les dossiers, repérer ceux qui sont assignés au technicien connecté et ouvrir leur suivi.

La capture mobile UX-04 disponible montre cet écran « Maintenance et interventions ». Le wireframe ci-dessous décrit donc l'interface observée, sans ajouter de compteurs ou de filtres qui ne sont pas démontrés.

```text
┌──────────────────────────────────────────────┐
│ RoboCare Sentinel     [Paramètres] [Compte]  │
├──────────────────────────────────────────────┤
│ Technicien biomédical           [Déconnexion]│
│                                              │
│ Maintenance et interventions                 │
│ [Toutes] [Assignées à moi]                   │
│                                              │
│ ┌──────────────────────────────────────────┐ │
│ │ Intervention                             │ │
│ │ Réf. [DEMO-INCIDENT]                     │ │
│ │ [Intervention clôturée]  Étape 6 / 6     │ │
│ │ [Messages du dossier]                    │ │
│ │ Technicien assigné : [nom] (vous)        │ │
│ │ [Historique du dossier]                  │ │
│ └──────────────────────────────────────────┘ │
│                                              │
│ Accueil | Dossiers | Planning | Parc | Stock │
└──────────────────────────────────────────────┘
```

Éléments observés dans la capture mobile :
- En-tête « Technicien biomédical » et bouton de déconnexion.
- Section « Maintenance et interventions ».
- Filtres « Toutes » et « Assignées à moi ».
- Carte d'intervention avec référence, statut, progression, messages, technicien assigné et historique.
- Navigation basse : Accueil, Dossiers, Planning, Parc et Stock.

Limites de la preuve :
- La capture montre un dossier de démonstration déjà clôturé ; elle ne prouve pas à elle seule les états « à qualifier » ou « en cours ».
- Les compteurs « À qualifier / En cours / En attente » et les filtres par état/période de la première proposition ne sont pas visibles : ils sont retirés de ce wireframe.
- La capture desktop disponible dans UX-01 est le tableau de bord du responsable biomédical, pas celui du technicien. Elle ne doit pas être utilisée comme preuve d'un tableau de bord technicien.
- Le comportement responsive du tableau de bord technicien complet reste à vérifier avec un compte technicien et des dossiers dans plusieurs états.

## 4. Wireframe B — Parc et fiche équipement (écran UX-03 existant)

Objectif : consulter le parc, filtrer les équipements, sélectionner une fiche et comprendre les anomalies du rejeu avant de transmettre une information au responsable.

La capture desktop `01_parc_fiche_equipement.png` et la capture mobile `02_sage_femme_mobile.png` montrent l'interface UX-03 existante. Le schéma ci-dessous reprend les blocs réellement visibles.

```text
┌─────────────────────────────────────────────────────────────┐
│ RoboCare Sentinel                    [Profil] [Notifications]│
│ Parc / supervision des équipements        [FR/EN]            │
├─────────────────────────────────────────────────────────────┤
│ [Sélecteur équipement] [Reprendre] [Point suivant]           │
│ [État simulé + source : rejeu synthétique]                    │
│                                                             │
│ ÉTAT DU PARC — REJEU                                         │
│ Normal [n] | Vigilance [n] | Critique [n] | Sans données [n] │
│                                                             │
│ PARC DU PÉRIMÈTRE — TABLEAU FILTRABLE                        │
│ [État v] [Service v] [Rechercher un équipement]              │
│ Équipement | Service | Criticité | État | Indice | Point     │
│ ...                                                         │
│                                                             │
│ FICHE ÉQUIPEMENT — [nom / identifiant]                       │
│ Identifiant | Famille | Service | Criticité                  │
│ État au dernier point | Dernier point | Source               │
│                                                             │
│ HISTORIQUE DES ANOMALIES — REJEU                             │
│ Point / heure / état précédent → état suivant               │
│                                                             │
│ FENÊTRE DES GRAPHIQUES [Tous les points v]                   │
│ SIGNAL SÉQUENTIEL       DÉLAI DE RÉCEPTION                   │
│ [graphe]                [graphe]                             │
│                                                             │
│ MAINTENANCE — AIDE À LA DÉCISION SIMULÉE                     │
│ Préventif | Prédiction | Prévision | Correctif               │
│ Recommandation / risque futur — projection du rejeu          │
│                                                             │
│ MÉDIAS DOCUMENTAIRES | ALERTES AUTOMATIQUES                 │
│ JOURNAL TECHNIQUE DU REJEU | VEILLE BIOMÉDICALE              │
└─────────────────────────────────────────────────────────────┘
```

Éléments réellement visibles dans les captures :
- Tableau du parc visible par défaut, priorité critique puis vigilance, sans données, normal.
- Filtres par état et service, recherche libre et compteur d'équipements affichés.
- Fiche : identifiant, famille, service, criticité, état, dernier point horodaté et source.
- Historique des anomalies limité aux points rejoués.
- Fenêtre des graphiques : tous les points, quatre ou deux derniers (options décrites dans UX-03).
- Graphiques de signal séquentiel et de délai de réception simulé.
- Aide à la décision simulée : préventif, prédiction, prévision, correctif, recommandation et projections.
- Médias documentaires, alertes automatiques, journal technique et lien de veille biomédicale FDA.
- Sur mobile, la table est adaptée en cartes et la navigation reste accessible.

Limites à afficher dans le wireframe :
- Les états, indices, délais et anomalies sont issus d'un rejeu synthétique de huit points ; aucun capteur réel n'est raccordé.
- Les heures sont celles du rejeu, pas une mesure de disponibilité réelle.
- L'historique des anomalies n'est pas persisté côté serveur.
- Les médias sont documentaires et ne constituent pas une télémétrie.
- Les indicateurs « prédiction », « prévision » et « risque futur » sont des aides simulées, pas des prédictions cliniques validées.
- La veille FDA est une consultation externe ; elle ne prouve pas une intégration automatique ou une validation réglementaire du système.
- La capture mobile montre le périmètre d'un profil sage-femme (maternité / néonatologie) ; elle ne prouve pas à elle seule les droits du technicien.

## 5. Wireframe C — Détail et suivi d'intervention

Objectif : rendre visibles l'état du dossier, le technicien responsable et la chronologie des actions. La capture desktop UX-04 disponible montre un dossier **déjà clôturé** ; elle ne montre pas le formulaire de saisie d'une intervention en cours.

### C1. Écran observé — dossier clôturé

```text
┌──────────────────────────────────────────────────────────────┐
│ Intervention                                                 │
│ Réf. DEMO-INCIDENT                                           │
│ [Intervention clôturée]  progression 6/6 · Dossier clôturé  │
│ [Messages du dossier]                                       │
│                                                              │
│ Technicien assigné : tech-deux                               │
│                                                              │
│ ▼ Historique du dossier (7)                                  │
│ • Clôturer l'intervention — Responsable biomédical           │
│   Intervention consignée → Intervention clôturée            │
│ • Enregistrer l'intervention — Technicien biomédical        │
│   Validé techniquement → Intervention consignée              │
│ • Réassignation → tech-deux — Responsable biomédical        │
│ • Valider techniquement — Responsable biomédical            │
│ • Qualifier — Technicien biomédical                          │
│ • Assignation → technicien — Responsable biomédical         │
│ • Signaler — Médecin                                         │
└──────────────────────────────────────────────────────────────┘
```

Éléments visibles dans la capture `01_dossier_cloture_historique.png` :
- Référence `DEMO-INCIDENT` et badge « Intervention clôturée ».
- Progression de maintenance « Étape 6 / 6 · Dossier clôturé ».
- Accès aux messages du dossier.
- Nom du technicien assigné (`tech-deux`).
- Historique chronologique de sept événements, avec rôle de l'acteur et transition d'état.
- Un second bloc « Dossier de remplacement » apparaît sous le dossier d'intervention ; il possède son propre état et son historique. Il ne faut pas le confondre avec l'intervention initiale.

### C2. État « intervention consignée » — scénario automatisé UX-04

La recette navigateur UX-04 exécutée dans le workflow TP09 (run #486, étape « UX-04 named assignment, reassignment and manager closure recipe ») est passée avec succès. Le script vérifie explicitement qu'après l'enregistrement :
- l'état serveur devient `recorded` (« Intervention consignée ») ;
- le technicien qui vient de consigner ne voit pas le bouton « Clôturer l'intervention » ;
- le responsable biomédical retrouve ensuite l'action de clôture, avec une confirmation qui rappelle la décision humaine.

Schéma fonctionnel de cet état, reconstitué à partir des assertions du scénario — **ce n'est pas une capture d'écran** :

```text
┌──────────────────────────────────────────────────────────────┐
│ Intervention                                                 │
│ Réf. DEMO-INCIDENT                                           │
│ [Intervention consignée]                                     │
│ [Messages du dossier]                                        │
│                                                              │
│ Technicien assigné : tech-deux                               │
│                                                              │
│ [Historique du dossier]                                      │
│                                                              │
│ Vue technicien : pas de bouton « Clôturer l'intervention »   │
│ La clôture reste réservée au responsable biomédical.        │
└──────────────────────────────────────────────────────────────┘
```

**Limite de preuve :** le scénario initial ne capturait que l'état clôturé. La recette mise à jour capture aussi l'état `recorded` ; voir la preuve CI et les limites de validation humaine ci-dessous.

### C3. Règles d'action — spécification fonctionnelle UX-04

- Seul le responsable biomédical assigne ou réassigne.
- Une fois le dossier assigné, seul le technicien assigné peut effectuer les actions techniques autorisées (`qualify`, `record`, `recommend_replacement`). Les autres techniciens consultent le dossier sans bouton d'action.
- La clôture (`recorded → closed`) et la réouverture (`recorded → technically_validated`) sont réservées au responsable biomédical.
- Le technicien consigne l'intervention ; il ne réalise pas la clôture finale.

**À ne pas présenter comme vérifié visuellement :** le formulaire de qualification, les champs d'observations, le temps passé, les pièces utilisées et le bouton de compte rendu en cours d'intervention. Ils restent à capturer et à vérifier avec un compte technicien assigné sur un dossier non clôturé.

## 6. Wireframe D — États d'erreur et cas particuliers

Objectif : expliquer l'erreur sans déclencher une action métier non maîtrisée.

### D1. Erreurs et contrôles attestés par les recettes et spécifications

| Situation | Preuve disponible | Présentation UX à conserver |
|---|---|---|
| Identifiant ou mot de passe incorrect | Capture UX-02 `01_connexion_erreur.png` (également visible sur mobile) | Message explicite « Identifiant ou mot de passe incorrect », au-dessus du formulaire ; ne pas révéler lequel des deux champs est erroné |
| Session bientôt expirée | Capture UX-02 `02_avertissement_expiration.png` | Avertissement avec temps restant et deux choix : « Rester connecté » / « Se déconnecter » |
| Accès refusé (403 `operation_denied`) | Contrat API et règles RBAC documentés dans UX-04 | Action interdite selon le rôle ou l'état ; expliquer le refus sans révéler d'information hors périmètre |
| État périmé (409 `stale_state`) | Contrat UX-01 : comparaison de `expected_state`, aucune écriture en cas de conflit ; recette UX-01 vérifie le 409 sans écriture | « Ce dossier a été modifié depuis son ouverture » ; recharger, sans rejouer automatiquement l'action |
| Assignation indisponible (503 `assignment_unavailable`) | UX-04 : repli documenté et testé sans migration v9 | « L'assignation est temporairement indisponible » ; ne pas simuler une assignation réussie et suivre la procédure prévue |

Les captures UX-02 sont des artefacts de recette navigateur automatisée sur environnement local et données synthétiques ; elles attestent le rendu capturé, pas une validation par des utilisateurs réels.

### D2. Cas proposés — encore à vérifier

| Situation | Présentation UX proposée | Vérification nécessaire |
|---|---|---|
| Aucun dossier assigné | Filtre « Assignées à moi » : message « Aucun dossier ne vous est assigné. » | **Vérifié** par la recette Chromium `scripts/ux04_assignment_recipe.py` : le second technicien, non assigné, sélectionne le filtre et le message devient visible. Exécution TP09 run #492 (recette UX-04) ; données synthétiques. |
| Flux du parc indisponible avant toute réponse | Afficher « Gris — flux inaccessible » et « Aucun nouveau flux mesuré. » | **Comportement présent dans le code** (`equipment_ui.js`) ; une assertion Playwright a été ajoutée à `scripts/ux03_equipment_recipe.py` pour simuler un HTTP 503. Résultat CI à attendre. |
| Flux indisponible après une première réponse | Conserver la dernière vue, afficher « Gris — actualisation interrompue ; dernière vue conservée » et signaler que les données ne sont plus actualisées | **Comportement présent dans le code** (`equipment_ui.js`) ; une assertion Playwright a été ajoutée pour simuler la coupure après une première réponse. Résultat CI à attendre. |
| Signal synthétique absent | État gris « Sans données », valeur « — » dans le tableau et « Signal absent » dans la fiche / le graphe | **Comportement présent** pour le scénario du scanner `SIM-005` au point 8 (`equipment_monitor.py`, `equipment_ui.js`). Une assertion Playwright a été ajoutée à la recette UX-03 ; résultat CI à attendre. |
| Capteur réel / donnée inconnue | Afficher explicitement « ND » pour l'état du capteur réel, sans le confondre avec le signal synthétique absent | **Non démontré dans l'interface** : l'API renvoie `real_sensor_status: "ND"` et `real_sensor_freshness: "ND"`, mais `equipment_ui.js` ne consomme pas ces champs. À traiter comme évolution UX séparée si l'équipe veut exposer cette information. |

Les cas « aucun dossier assigné » et les rendus existants du flux indisponible / signal synthétique absent sont distingués des nouvelles assertions en attente d'exécution CI. Les recettes utilisent des comptes et données synthétiques ; elles ne constituent pas une validation par des utilisateurs réels ni une vérification en production. Le champ `ND` du capteur réel n'est pas encore affiché.

## 7. Parcours de navigation

```mermaid
flowchart TD
  A[Connexion] --> B[Tableau de bord technicien]
  B --> C[Mes interventions]
  B --> D[Parc / fiche équipement]
  D --> E[Alerte candidate et provenance]
  E --> F[Dossier lié]
  C --> F
  F --> G{Action autorisée ?}
  G -->|Non| H[Lecture seule / explication]
  G -->|Oui| I[Qualification ou compte rendu]
  I --> J[Historique mis à jour]
  J --> K[Revue par responsable]
  K --> L[Clôture ou réouverture par responsable]
  F --> M{Erreur ou conflit ?}
  M -->|Oui| N[Message explicite + rechargement]
```

## 8. Vérifications avant validation collective

- [ ] Confronter les quatre wireframes aux écrans réels de la branche intégrée.
- [ ] Joindre les captures desktop et mobile de la recette UX-04 (données synthétiques).
- [x] Exécuter la recette UX-04 mise à jour et vérifier l'artefact `00_dossier_recorded_avant_cloture.png` : la capture montre `Intervention consignée` avant la clôture par le responsable (run TP09 #492, PASS).
- [ ] Vérifier les vues avec au moins un compte technicien assigné, un autre technicien et un responsable biomédical.
- [ ] Vérifier les états 403, 409, 503 et l'absence de dossier.
- [ ] Confronter les messages de connexion incorrecte et d'avertissement d'expiration aux captures UX-02 ; tester la reconnexion effective, pas seulement le rendu de l'avertissement.
- [ ] Confirmer que le technicien ne peut pas assigner, réassigner ou clôturer.
- [ ] Faire relire les parcours par Omar (binôme), Gémima (relais) et Elias (relecteur).
- [ ] Consigner explicitement la validation du groupe dans Jira.

## 9. Limites et statut

- Ce livrable est une spécification/wireframe fonctionnel, pas une preuve de test utilisateur.
- La recette TP09 run #486 a validé l'étape UX-04 (assignation, réassignation, consignation, clôture réservée au responsable, historique, libellés anglais et contrôles d'accessibilité).
- Les captures UX-02 de la même exécution montrent l'erreur d'identifiants invalides et l'avertissement de session bientôt expirée avec ses deux actions.
- La recette UX-04 capture `00_dossier_recorded_avant_cloture.png` juste après la consignation et avant la clôture. La capture a été vérifiée dans l'artefact CI `rcs-ux04-recipe` du run TP09 #492 (PASS) : badge « Intervention consignée », progression 5/6, technicien assigné et historique visibles ; aucun bouton de clôture n'est affiché côté technicien.
- Les tests locaux décrits dans UX-04 ne prouvent ni validation par des utilisateurs réels, ni recette Render, ni migration distante.
- Le document ne ratifie pas les décisions d'équipe et ne vaut pas validation ergonomique collective.

**Statut proposé : prêt pour revue visuelle et validation du groupe ; ticket RCS-44 à conserver En revue jusque-là.**


### Actualisation de la preuve CI — 17/12/2026

Le [run TP09 #504](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/50163540446) sur `c2cd2893fe0216ba3bb870b1df79b457915f842e` est PASS. Le journal confirme le scénario UX-04 (assignation, réassignation et clôture réservée au responsable) et la publication de l'[artefact rcs-ux04-recipe](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/50163540446/artifacts/17165279175). Le script sur ce SHA contient explicitement la capture `00_dossier_recorded_avant_cloture.png` ainsi que les captures de clôture et mobile. Le contenu visuel de ce nouvel artefact n'a pas été réinspecté lors de cette actualisation ; la référence #492 reste historique. Les validations métier par les membres et sur Azure restent à réaliser.


### Vérification visuelle de l'artefact du 18/12/2026

[TP09 — visual platform recipe, run 50194788188](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/50194788188) **PASS** sur `69785fe41afbeb8fc2151eade8dea810426c8b43` (33/33 workflows réussis au relevé). [Artefact UX-04 17181647895](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/50194788188/artifacts/17181647895), téléchargé et contrôlé : SHA-256 `728f04cbcf228d92e66e66efbc903c2cfbcdb1f32333efd73ae1cbfd868802d3`, égal à celui publié par GitHub. Les trois PNG ont été ouverts et examinés :

| Capture | Dimensions | Résultat observé |
|---|---|---|
| 00_dossier_recorded_avant_cloture.png | 1001 × 824 | Intervention consignée, étape 5/6 ; technicien fictif assigné ; six événements ; aucun bouton de clôture visible |
| 01_dossier_cloture_historique.png | 1001 × 1102 | Intervention clôturée, étape 6/6 ; sept événements dont clôture par le responsable ; dossier de remplacement distinct |
| 02_technicien_mobile.png | 390 × 923 | Écran technicien en format mobile ; dossier clôturé, historique repliable, navigation inférieure, contenu principal visible |

Empreintes des PNG :

```
58caf944faa6f60a3ea9d6eb80ef27a442f7541d4d7845e543de700145dd1cb1  00_dossier_recorded_avant_cloture.png
0a914e4336ded7eecec8455cc0982ee019fdb67d89a5c835b21ec0c6748a28f0  01_dossier_cloture_historique.png
3cbef2f8b105fdaf84fe49d9a1eeff4a6a100238f8af4a1252ab4dfe14d085eb  02_technicien_mobile.png
```

Les captures et le journal PASS attestent une recette navigateur CI, avec comptes fictifs et serveur local. Elles ne représentent ni une recette authentifiée Azure ni un test utilisateur humain. La navigation inférieure mobile présente un élément à droite partiellement visible dans cette capture ; à examiner lors de la recette humaine, sans changer l'UX pendant le gel. L'artefact expire le 18/03/2027 ; conserver les preuves autorisées dans le dossier de remise. Les cases de validation humaine restent ouvertes.
