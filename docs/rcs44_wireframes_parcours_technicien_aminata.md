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

## 3. Wireframe A — Tableau de bord technicien

Objectif : permettre au technicien d'identifier rapidement ses interventions et les actions attendues.

```text
┌──────────────────────────────────────────────────────────────┐
│ RoboCare Sentinel     Mon activité > Tableau de bord   FR/EN │
│ Espace : TECHNICIEN                         [Profil] [Quitter]│
├──────────────────────────────────────────────────────────────┤
│ Bonjour, [Prénom]                                             │
│ Voici les actions qui nécessitent votre attention.            │
│                                                              │
│ [Interventions assignées] [À qualifier] [En cours] [En attente]│
│                                                              │
│ FILTRES : [Toutes] [Assignées à moi] [État v] [Période v]      │
│                                                              │
│ MES INTERVENTIONS                                             │
│ ┌──────────┬─────────────┬──────────────┬───────────┐         │
│ │ Dossier  │ Équipement  │ État         │ Action    │         │
│ ├──────────┼─────────────┼──────────────┼───────────┤         │
│ │ RCS-…    │ EQ-…        │ À qualifier  │ [Ouvrir]  │         │
│ │ RCS-…    │ EQ-…        │ En cours     │ [Ouvrir]  │         │
│ └──────────┴─────────────┴──────────────┴───────────┘         │
│                                                              │
│ Source : données de démonstration / provenance affichée      │
└──────────────────────────────────────────────────────────────┘
```

Comportement :
- Le filtre « Assignées à moi » limite la liste aux dossiers de l'utilisateur connecté.
- Le badge « Intervention consignée » ne doit pas être confondu avec « Intervention clôturée ».
- Sur mobile, tableau converti en cartes lisibles, sans défilement horizontal obligatoire.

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
