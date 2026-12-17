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

## 4. Wireframe B — Alerte et fiche équipement

Objectif : comprendre le signal et son contexte avant toute action.

```text
┌──────────────────────────────────────────────────────────────┐
│ Parc > Équipement EQ-…                         [Retour]       │
├──────────────────────────────────────────────────────────────┤
│ [Nom équipement]   [État / disponibilité]   [Source : REJEU] │
│                                                              │
│ INFORMATIONS                                                  │
│ Famille | Site | Identifiant | Dernière mise à jour           │
│                                                              │
│ SIGNAL / ALERTE                                               │
│ Type de signal : [libellé]                                    │
│ Gravité : [niveau]       Confiance : [valeur ou ND]            │
│ Origine : [mesure / rejeu / modèle]                            │
│ Fenêtre temporelle : [période]                                │
│                                                              │
│ EXPLICATION                                                   │
│ [Résumé factuel]                                              │
│ [Sources / éléments utilisés]                                 │
│ [Limites et incertitudes]                                     │
│                                                              │
│ [Consulter le dossier]     [Historique des anomalies]         │
└──────────────────────────────────────────────────────────────┘
```

Comportement :
- Les états et anomalies du parc provenant du rejeu de huit points sont étiquetés comme synthétiques.
- Une confiance inconnue est affichée « ND », jamais remplacée par une valeur inventée.
- L'alerte n'est pas une décision ni un ordre de maintenance.

## 5. Wireframe C — Détail et suivi d'intervention

Objectif : permettre au technicien assigné de traiter le dossier et de consigner son intervention.

```text
┌──────────────────────────────────────────────────────────────┐
│ Dossiers > RCS-…                         [État : Assigné]     │
├──────────────────────────────────────────────────────────────┤
│ Équipement : EQ-…             Technicien assigné : [Nom] (vous)│
│ Résumé du signal : [résumé + provenance]                      │
│                                                              │
│ ÉTAPES                                                       │
│ 1 Signal → 2 Qualification → 3 Validation → 4 Intervention  │
│                                      → 5 Compte rendu → 6 Clôture│
│                                                              │
│ DÉTAIL TECHNIQUE                                              │
│ [Description / observations autorisées]                      │
│ [Actions réalisées]                                          │
│ [Temps passé] [Pièces utilisées]                              │
│                                                              │
│ [Qualifier] [Consigner l'intervention]                         │
│                                                              │
│ HISTORIQUE                                                   │
│ • Assignation → [Nom] · date/heure                            │
│ • Action technique → [état] · date/heure                      │
│                                                              │
│ Note : la clôture finale est réservée au responsable habilité.│
└──────────────────────────────────────────────────────────────┘
```

Comportement :
- Les actions techniques sont proposées uniquement au technicien assigné.
- Le technicien consigne le travail ; il ne clôture pas lui-même le dossier.
- L'historique affiche les événements autorisés au rôle courant.
- L'étape suivante et les actions disponibles dépendent de l'état serveur.

## 6. Wireframe D — États d'erreur et cas particuliers

| Situation | Présentation attendue | Action proposée |
|---|---|---|
| Session expirée | « Votre session a expiré » | Se reconnecter |
| Accès refusé (403) | « Vous n'êtes pas autorisé à effectuer cette action » | Retour au dossier / contacter responsable |
| État périmé (409) | « Ce dossier a été modifié depuis son ouverture » | Recharger ; ne pas rejouer automatiquement l'action |
| Assignation indisponible (503) | « Fonction d'assignation temporairement indisponible » | Conserver le dossier ; procédure manuelle |
| Aucun dossier assigné | État vide explicite, sans graphique à zéro | Consulter le responsable |
| Service ou source indisponible | Afficher l'indisponibilité et la dernière donnée horodatée | Réessayer ; ne pas présenter l'ancienne donnée comme fraîche |
| Donnée inconnue | Afficher « ND » | Ne pas déduire une valeur |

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
- [ ] Vérifier les vues avec au moins un compte technicien assigné, un autre technicien et un responsable biomédical.
- [ ] Vérifier les états 403, 409, 503 et l'absence de dossier.
- [ ] Confirmer que le technicien ne peut pas assigner, réassigner ou clôturer.
- [ ] Faire relire les parcours par Omar (binôme), Gémima (relais) et Elias (relecteur).
- [ ] Consigner explicitement la validation du groupe dans Jira.

## 9. Limites et statut

- Ce livrable est une spécification/wireframe fonctionnel, pas une preuve de test utilisateur.
- Les captures citées dans UX-04 sont des artefacts de recette navigateur locale ; elles doivent être récupérées et jointes à la revue si elles ne sont pas déjà disponibles.
- Les tests locaux décrits dans UX-04 ne prouvent ni validation par des utilisateurs réels, ni recette Render, ni migration distante.
- Le document ne ratifie pas les décisions d'équipe et ne vaut pas validation ergonomique collective.

**Statut proposé : prêt pour revue visuelle et validation du groupe ; ticket RCS-44 à conserver En revue jusque-là.**
