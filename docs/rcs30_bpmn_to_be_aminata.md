# RCS-30 — Processus TO BE et BPMN détaillé

Pilote fonctionnel : Aminata. Binôme : Omar. Relecteur : Elias. État : proposition documentée, à valider collectivement.

## Périmètre
Cycle quotidien habilité, maintenance préventive, prédictive et corrective, assignation, intervention, contrôle humain, remplacement et achat simulé. Le responsable biomédical coordonne ; le technicien réalise les opérations techniques ; le manipulateur contribue aux vérifications de son domaine ; l'acheteur traite les demandes approuvées. Aucune commande machine, décision clinique ou remise en service automatisée. Aucune commande fournisseur réelle.

## Diagramme fonctionnel
```mermaid
flowchart TD
 S((Début)) --> A[Inventaire équipement]
 A --> B[Contrôle quotidien et maintenance périodique]
 B --> C{Signal ou échéance ?}
 C -- Non --> B
 C -- Oui --> D[Créer signalement horodaté]
 D --> E[Contrôler qualité, provenance et droits]
 E --> F{Données suffisantes ?}
 F -- Non --> X[Quarantaine / demander complément]
 X --> H[Revue humaine responsable biomédical]
 F -- Oui --> G[Baseline ou modèle : signal + confiance]
 G --> I[Alerte candidate avec sources et version]
 I --> H
 H --> J{Décision humaine}
 J -- Rejet --> K[Motif et trace de rejet]
 J -- Surveillance --> L[Planifier surveillance]
 J -- Intervention --> M[Qualifier type et priorité]
 M --> N[Assigner technicien]
 N --> O[Diagnostic technique documenté]
 O --> P{Réparable ?}
 P -- Oui --> Q[Intervention et pièces utilisées]
 Q --> R[Contrôle après intervention]
 R --> T{Contrôle humain concluant ?}
 T -- Non --> O
 T -- Oui --> V[Remise en service par personne habilitée]
 P -- Non --> W[Dossier remplacement]
 W --> Y[Étude stock, budget et devis]
 Y --> Z{Approbation ?}
 Z -- Non --> AA[Attente ou refus motivé]
 Z -- Oui --> AB[Commande fournisseur simulée]
 AB --> AC[Réception et contrôle]
 AC --> Q
 K --> AD[Clôture et historique]
 L --> AD
 V --> AD
 AA --> AD
 AD --> AE[Indicateurs et retour d'expérience]
 AE --> B
```

## Entrées / sorties
- Inventaire : fiche équipement, famille, identifiant interne, responsable.
- Surveillance : données autorisées, unité, période, provenance et échéance ; sortie = observation horodatée.
- Qualification : source, complétude, cohérence, droits ; sortie = données acceptées ou quarantaine motivée.
- Analyse : données validées, baseline/modèle/version ; sortie = signal, confiance, limites et références.
- Revue humaine : alerte et contexte ; sortie = accepter, rejeter, surveiller ou demander un complément.
- Assignation : décision et priorité ; sortie = technicien responsable et événement d'audit.
- Intervention : ordre et procédure locale ; sortie = actions, pièces, temps et compte rendu.
- Contrôle : résultats et critères locaux ; sortie = validation humaine ou escalade.
- Remplacement : justification, stock, devis, budget ; sortie = demande simulée approuvée/refusée et réception.
- Clôture : validation et compte rendu ; sortie = historique et indicateurs.

## Exceptions
Données absentes/incohérentes/non autorisées : quarantaine. Modèle indisponible : procédure manuelle ou baseline identifiée. Confiance insuffisante/source absente : abstention et revue humaine. Sources contradictoires : présenter les deux versions, demander arbitrage. Alerte rejetée : motif obligatoire. Technicien indisponible : réassignation par responsable. Intervention non concluante : escalade, aucune remise en service automatique. Stock insuffisant/budget refusé : attente motivée, aucune commande réelle. Accès non autorisé/action machine : refus serveur et journal minimisé.

## Responsabilités et critères
Le responsable biomédical qualifie/assigne/clôture ; le technicien intervient ; la personne habilitée valide la remise en service ; l'acheteur traite la demande simulée. À faire confirmer : couloirs, entrées/sorties, cas d'exception, parcours préventif/prédictif/correctif/remplacement. Cette vue Mermaid est un diagramme fonctionnel de revue ; si un fichier BPMN 2.0 natif est exigé, conversion dans un modeleur et validation nécessaires avant clôture.

## Agenda et pièces de rechange
Pour rendre le processus opérationnel complet, ajouter au flux de planification une étape explicite de consultation de l'agenda (disponibilité du technicien et créneau d'intervention), puis une vérification des pièces nécessaires : stock disponible, réservation, demande d'achat simulée si indisponible, réception et rattachement à l'intervention. En cas d'indisponibilité du technicien ou de la pièce, conserver l'intervention en attente, proposer un nouveau créneau et demander une validation humaine. Aucun achat réel ni commande automatique n'est prévu dans le périmètre de la démo.


## Relecture croisée avec UX-04 et périmètre réellement disponible (17/12/2026)

Le document `docs/91_rcs_ux04_assignation_interventions.md` décrit déjà un parcours implémenté et testé localement. Le TO BE doit donc le réutiliser, et non redéfinir une assignation fictive :
- Le responsable biomédical assigne/réassigne ; le technicien assigné réalise les actions techniques.
- Les dossiers assignés sont filtrés par technicien ; le tableau de bord du responsable expose notamment les dossiers ouverts non assignés et ceux en attente de clôture.
- La clôture `recorded → closed` et la réouverture `recorded → technically_validated` sont réservées au responsable et restent humaines.
- L'assignation/réassignation est tracée dans l'historique ; les contrôles d'accès sont appliqués côté serveur.
- La recette UX-04 documente 17 tests ciblés, une suite locale de 527 tests OK (avec 6 ignorés), une recette PostgreSQL locale et une recette navigateur. Ces résultats sont des preuves locales documentées par UX-04, pas une validation métier collective de RCS-30 ni une preuve de déploiement distant.

**Limite importante :** UX-04 ne fournit pas encore de gestion de charge ou de disponibilité des techniciens, de calendrier partagé, ni de notification au technicien. Le flux de RCS-30 doit donc représenter la consultation de disponibilité comme une étape métier proposée/à confirmer, et non comme une fonction actuellement implémentée. Aucune migration PostgreSQL distante v9 n'est déclarée appliquée dans UX-04.

## Parcours TO BE consolidé — responsabilités et transitions

| Étape | Responsable principal | Entrée | Sortie / transition | Contrôle |
|---|---|---|---|---|
| 1. Détection / signalement | Manipulateur ou système de surveillance | Équipement, observation, mesure autorisée | Incident `reported` horodaté | Données autorisées, provenance et complétude |
| 2. Qualification | Responsable biomédical, avec appui technique | Incident et contexte | Incident `qualified` ou demande de complément | Pas de gravité clinique inventée ; abstention si contexte insuffisant |
| 3. Analyse d'aide | Baseline/modèle et assistant documentaire | Données qualifiées, notices et sources | Alerte candidate, confiance et références | Signal, gravité et confiance restent distincts ; aucune action autonome |
| 4. Décision | Responsable biomédical | Alerte et éléments sourcés | Rejeter, surveiller ou demander intervention | Décision humaine, motif et trace |
| 5. Assignation | Responsable biomédical | Incident qualifié / intervention validée techniquement | Technicien nommé, état inchangé, événement d'assignation | Assignation unique, réassignation contrôlée, accès serveur |
| 6. Planification | Responsable biomédical / coordination | Technicien, priorité, contraintes de service | Créneau proposé et confirmé | Disponibilité non gérée par UX-04 actuellement ; confirmation manuelle |
| 7. Préparation | Technicien + magasin/acheteur si nécessaire | Intervention et pièces requises | Pièces réservées ou attente d'approvisionnement | Vérifier stock ; achat uniquement simulé et approuvé |
| 8. Intervention | Technicien assigné | Ordre, créneau, procédure et pièces | Compte rendu `recorded` | Identité, actions, temps, pièces et résultat tracés |
| 9. Contrôle et clôture | Responsable biomédical / personne habilitée | Compte rendu et résultats de contrôle | `closed` ou réouverture `technically_validated` | Remise en service par personne habilitée ; jamais automatique |
| 10. Retour d'expérience | Responsable biomédical | Historique clôturé | Indicateurs et ajustements | Journal minimisé ; pas de réutilisation comme données d'entraînement sans gouvernance |

## Transitions et cas d'exception à faire apparaître dans le BPMN

- **Données absentes, incohérentes ou non autorisées :** mise en attente/quarantaine, demande de complément ; pas d'analyse présentée comme certaine.
- **Modèle ou source indisponible :** procédure manuelle ou baseline explicitement identifiée ; signaler l'indisponibilité.
- **Alerte non pertinente :** rejet avec motif et historique ; pas d'intervention créée automatiquement.
- **Technicien indisponible :** responsable réassigne ou propose un autre créneau ; le système actuel ne calcule pas la charge/disponibilité.
- **Pièce indisponible :** intervention en attente ; vérifier stock, proposer approvisionnement simulé, validation budgétaire humaine, réception et rattachement à l'intervention.
- **Échec de contrôle après intervention :** retour au diagnostic ou escalade ; pas de clôture ni de remise en service automatique.
- **État périmé / conflit de mise à jour :** refus serveur (409 `stale_state`) et relecture du dossier avant nouvelle action.
- **Rôle non autorisé :** refus serveur (403), sans changement d'état.
- **Migration d'assignation absente sur la base :** fonction indisponible (503) selon la recette UX-04 ; aucune migration distante n'est présumée appliquée.
- **Budget refusé / achat non approuvé :** dossier en attente ou refus motivé ; aucune commande fournisseur réelle.

## Diagramme fonctionnel consolidé (swimlanes simplifiées)

```mermaid
flowchart LR
 subgraph U["Manipulateur / surveillance"]
  A["Observation ou échéance"] --> B["Signalement horodaté"]
 end
 subgraph R["Responsable biomédical"]
  C["Qualifier le dossier"] --> D{"Données suffisantes ?"}
  D -- Non --> E["Demander complément / quarantaine"]
  D -- Oui --> F["Revoir signal et sources"]
  F --> G{"Décision humaine"}
  G -- Rejet --> H["Motiver et tracer le rejet"]
  G -- Surveillance --> I["Planifier surveillance"]
  G -- Intervention --> J["Assigner / réassigner"]
  J --> K["Confirmer manuellement un créneau"]
  Q["Revoir compte rendu"] --> S{"Contrôle concluant ?"}
  S -- Non --> T["Réouvrir / escalader"]
  S -- Oui --> V["Clôturer après validation habilitée"]
 end
 subgraph IA["Service d'aide documentaire / analyse"]
  L["Baseline ou modèle"] --> M["Alerte candidate : signal, confiance, sources"]
 end
 subgraph T["Technicien assigné"]
  N["Préparer intervention et vérifier pièces"] --> O{"Pièces disponibles ?"}
  O -- Oui --> P["Intervenir et consigner"]
  O -- Non --> W["Attendre approvisionnement approuvé"]
  W --> P
 end
 B --> C
 D -- Oui --> L
 M --> F
 K --> N
 P --> Q
 T --> N
 E --> C
 H --> Z["Historique / indicateurs"]
 I --> Z
 V --> Z
```

Le diagramme est une vue fonctionnelle en couloirs simplifiés, pas encore un BPMN 2.0 natif. Les tâches de calendrier, disponibilité et approvisionnement sont des étapes métier proposées ; elles ne doivent pas être présentées comme des fonctions livrées. Le groupe doit valider les rôles, transitions, événements et exceptions, puis convertir en BPMN 2.0 avec un modeleur si le format natif est exigé.

## Point Jira et validation attendue

RCS-30 est lié comme doublon à RCS-36, qui est indiqué Done avec le libellé « [DOUBLON — NE PAS UTILISER] ». Ne pas déplacer le travail ni fermer RCS-30 sur cette seule base : conserver RCS-30 comme ticket de suivi jusqu'à clarification par l'équipe. Le critère de RCS-30 reste « BPMN validé avec entrées/sorties et cas exceptionnels ».

À demander au binôme Omar et au relecteur Elias :
1. Confirmer le parcours métier et les couloirs.
2. Confirmer si le calendrier et la disponibilité sont hors périmètre ou à représenter comme processus manuel.
3. Confirmer les règles de stock, réservation, approvisionnement simulé et contrôle après intervention.
4. Valider les exceptions et le diagramme ; confirmer si un export BPMN 2.0 natif est obligatoire pour le cours.

**État honnête :** le processus est consolidé et documenté avec les règles UX-04 existantes ; la validation collective et, si nécessaire, le fichier BPMN 2.0 natif restent à obtenir. Aucun déploiement ni test supplémentaire n'est revendiqué ici.
