# RCS-30 — Processus TO BE et BPMN détaillé

Pilote fonctionnel : Aminata. Binôme : Omar. Relecteur : Elias. État : proposition documentée, à valider collectivement.

## Périmètre
Cycle quotidien habilité, maintenance préventive, prédictive et corrective, assignation, intervention, contrôle humain, remplacement et achat simulé. Le responsable biomédical coordonne ; le technicien réalise les opérations techniques ; le manipulateur contribue aux vérifications de son domaine ; l'acheteur traite les demandes approuvées. Aucune commande machine, décision clinique ou remise en service automatisée. Aucune commande fournisseur réelle.

## Diagramme fonctionnel
Voir le diagramme consolidé en couloirs ci-dessous, généré à partir du BPMN natif pour éviter les divergences.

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
Le responsable biomédical qualifie/assigne/clôture ; le technicien intervient ; la personne habilitée valide la remise en service ; l'acheteur traite la demande simulée. À faire confirmer : couloirs, entrées/sorties, cas d'exception, parcours préventif/prédictif/correctif/remplacement. Cette vue Mermaid est un diagramme fonctionnel de revue ; le fichier natif [BPMN 2.0](rcs30_processus_to_be.bpmn) est fourni ; le rendu du précédent SHA a été importé sans avertissement par Omar (Jira 11132) ; cette révision nécessite une nouvelle ouverture et une validation métier.

## Agenda et pièces de rechange
Le module Planning (voir [documentation](96_rcs_planification_maintenance.md)) fournit agenda, indisponibilités et détection de conflits. Le responsable confirme ou écarte les propositions. La vérification des pièces, leur réservation manuelle et l'approvisionnement simulé restent à distinguer du module Planning. En cas d'indisponibilité du technicien ou de la pièce, conserver l'intervention en attente, proposer un nouveau créneau et demander une validation humaine. Aucun achat réel ni commande automatique n'est prévu dans le périmètre de la démo.


## Relecture croisée avec UX-04 et périmètre réellement disponible (17/12/2026)

Le document `docs/91_rcs_ux04_assignation_interventions.md` décrit déjà un parcours implémenté et testé localement. Le TO BE doit donc le réutiliser, et non redéfinir une assignation fictive :
- Le responsable biomédical assigne/réassigne ; le technicien assigné réalise les actions techniques.
- Les dossiers assignés sont filtrés par technicien ; le tableau de bord du responsable expose notamment les dossiers ouverts non assignés et ceux en attente de clôture.
- La clôture `recorded → closed` et la réouverture `recorded → technically_validated` sont réservées au responsable et restent humaines.
- L'assignation/réassignation est tracée dans l'historique ; les contrôles d'accès sont appliqués côté serveur.
- La recette UX-04 documente 17 tests ciblés, une suite locale de 527 tests OK (avec 6 ignorés), une recette PostgreSQL locale et une recette navigateur. Ces résultats sont des preuves locales documentées par UX-04, pas une validation métier collective de RCS-30 ni une preuve de déploiement distant.

**Mise à jour :** le module Planning distinct d'UX-04 gère les indisponibilités `ABS-*`, les conflits 409 `planning_conflict`, la capacité et les propositions validées/écartées par le responsable. La migration v10 Neon a été rapportée le 17/12 dans Jira ; la recette hébergée reste à confirmer. Le stock est fictif et affiché, non réservé automatiquement.

## Parcours TO BE consolidé — responsabilités et transitions

| Étape | Responsable principal | Entrée | Sortie / transition | Contrôle |
|---|---|---|---|---|
| 1. Détection / signalement | Manipulateur ou système de surveillance | Équipement, observation, mesure autorisée | Incident `reported` horodaté | Données autorisées, provenance et complétude |
| 2. Qualification | Responsable biomédical, avec appui technique | Incident et contexte | Incident `qualified` ou demande de complément | Pas de gravité clinique inventée ; abstention si contexte insuffisant |
| 3. Analyse d'aide | Baseline/modèle et assistant documentaire | Données qualifiées, notices et sources | Alerte candidate, confiance et références | Signal, gravité et confiance restent distincts ; aucune action autonome |
| 4. Décision | Responsable biomédical | Alerte et éléments sourcés | Rejeter, surveiller ou demander intervention | Décision humaine, motif et trace |
| 5. Assignation | Responsable biomédical | Incident qualifié / intervention validée techniquement | Technicien nommé, état inchangé, événement d'assignation | Assignation unique, réassignation contrôlée, accès serveur |
| 6. Planification | Responsable biomédical / coordination | Technicien, priorité, contraintes de service | Créneau proposé et confirmé | Planning : disponibilité, conflits et confirmation humaine |
| 7. Préparation | Technicien + magasin/acheteur si nécessaire | Intervention et pièces requises | Pièces réservées ou attente d'approvisionnement | Vérifier stock ; achat uniquement simulé et approuvé |
| 8. Intervention | Technicien assigné | Ordre, créneau, procédure et pièces | Compte rendu `recorded` | Identité, actions, temps, pièces et résultat tracés |
| 9. Contrôle et clôture | Responsable biomédical / personne habilitée | Compte rendu et résultats de contrôle | `closed` ou réouverture `technically_validated` | Remise en service par personne habilitée ; jamais automatique |
| 10. Retour d'expérience | Responsable biomédical | Historique clôturé | Indicateurs et ajustements | Journal minimisé ; pas de réutilisation comme données d'entraînement sans gouvernance |

## Transitions et cas d'exception à faire apparaître dans le BPMN

- **Données absentes, incohérentes ou non autorisées :** mise en attente/quarantaine, demande de complément ; pas d'analyse présentée comme certaine.
- **Modèle ou source indisponible :** procédure manuelle ou baseline explicitement identifiée ; signaler l'indisponibilité.
- **Alerte non pertinente :** rejet avec motif et historique ; pas d'intervention créée automatiquement.
- **Technicien indisponible :** responsable réassigne ou propose un autre créneau ; le module Planning contrôle les disponibilités et conflits.
- **Pièce indisponible :** intervention en attente ; vérifier stock, proposer approvisionnement simulé, validation budgétaire humaine, réception et rattachement à l'intervention.
- **Échec de contrôle après intervention :** retour au diagnostic ou escalade ; pas de clôture ni de remise en service automatique.
- **État périmé / conflit de mise à jour :** refus serveur (409 `stale_state`) et relecture du dossier avant nouvelle action.
- **Rôle non autorisé :** refus serveur (403), sans changement d'état.
- **Migration d'assignation absente sur la base :** fonction indisponible (503) selon la recette UX-04 ; aucune migration distante n'est présumée appliquée.
- **Budget refusé / achat non approuvé :** dossier en attente ou refus motivé ; aucune commande fournisseur réelle.

## Diagramme fonctionnel consolidé (swimlanes simplifiées)

```mermaid
flowchart LR
 subgraph Lane_Signal["Manipulateur / surveillance"]
  StartEvent_Signal(["Signal détecté"])
  StartEvent_Preventive(["Échéance préventive / contrôle quotidien"])
  Task_Report["Créer le signalement horodaté"]
  Task_Monitor["Contrôle / surveillance périodique"]
  Gateway_MonitorTrigger{"Anomalie ou échéance ?"}
  Event_NextObservation(["Attendre le prochain contrôle"])
 end
 subgraph Lane_AI["Service d’aide / analyse"]
  Task_ValidateData["Contrôler qualité, provenance et droits"]
  Gateway_DataOK{"Données suffisantes et autorisées ?"}
  Task_Quarantine["Quarantaine et motif"]
  Task_Analyze["Exécuter baseline ou modèle identifié"]
  Task_CandidateAlert["Alerte candidate, confiance, limites et sources"]
 end
 subgraph Lane_Manager["Responsable biomédical / personne habilitée"]
  Task_AskComplement["Demander complément ou procédure manuelle"]
  Gateway_Complement{"Complément reçu ?"}
  Task_Review["Revue humaine de l’alerte et du contexte"]
  Gateway_Decision{"Décision humaine"}
  Task_Reject["Rejet motivé et historisé"]
  Task_Surveillance["Planifier surveillance"]
  Task_Assign["Qualifier priorité et assigner/réassigner"]
  Task_ConfirmSlot["Planifier le créneau via Planning"]
  Gateway_Slot{"Créneau sans conflit ?"}
  Task_ReplacementValidation["Valider techniquement le remplacement"]
  Task_ReviewReport["Contrôler compte rendu et résultats"]
  Gateway_ControlOK{"Contrôle humain concluant ?"}
  Task_Reopen["Réouvrir ou escalader"]
  Task_Close["Clôturer après validation habilitée"]
  Task_Feedback["Actualiser historique et indicateurs"]
  EndEvent_Closed(["Cycle clôturé"])
 end
 subgraph Lane_Tech["Technicien assigné / magasin"]
  Task_Diagnose["Diagnostic technique documenté"]
  Gateway_Repair{"Réparable ?"}
  Task_Prepare["Préparer intervention et vérifier pièces"]
  Gateway_Parts{"Pièces disponibles ?"}
  Task_WaitParts["Demander approvisionnement simulé"]
  Task_Replacement["Dossier remplacement"]
  Task_Intervene["Intervenir / installer et consigner"]
  Task_DiagnoseAgain["Reprendre diagnostic ou escalader"]
 end
 subgraph Lane_Finance["Finance / Achats"]
  Task_Budget["Arbitrage budgétaire, stock et devis"]
  Gateway_Budget{"Approbation ?"}
  Task_Order["Commande fournisseur simulée"]
  Task_Receive["Réception et contrôle"]
  Gateway_Supply{"Réception conforme ?"}
  Task_WaitDenied["Attente ou refus motivé"]
 end
 StartEvent_Signal --> Task_Report
 StartEvent_Preventive --> Task_Assign
 Task_Report --> Task_ValidateData
 Task_ValidateData --> Gateway_DataOK
 Gateway_DataOK -->|Non| Task_Quarantine
 Task_Quarantine --> Task_AskComplement
 Task_AskComplement --> Gateway_Complement
 Gateway_Complement -->|Oui| Task_ValidateData
 Gateway_Complement -->|Non : procédure manuelle| Task_Review
 Gateway_DataOK -->|Oui| Task_Analyze
 Task_Analyze --> Task_CandidateAlert
 Task_CandidateAlert --> Task_Review
 Task_Review --> Gateway_Decision
 Gateway_Decision -->|Rejet| Task_Reject
 Gateway_Decision -->|Surveillance| Task_Surveillance
 Gateway_Decision -->|Intervention| Task_Assign
 Task_Reject --> Task_Feedback
 Task_Surveillance --> Task_Monitor
 Task_Monitor --> Gateway_MonitorTrigger
 Task_Assign --> Task_ConfirmSlot
 Task_ConfirmSlot --> Gateway_Slot
 Gateway_Slot -->|Non : autre créneau / réassigner| Task_Assign
 Gateway_Slot -->|Oui| Task_Diagnose
 Task_Diagnose --> Gateway_Repair
 Gateway_Repair -->|Oui| Task_Prepare
 Gateway_Repair -->|Non| Task_Replacement
 Task_Replacement --> Task_ReplacementValidation
 Task_ReplacementValidation --> Task_Budget
 Task_Prepare --> Gateway_Parts
 Gateway_Parts -->|Oui| Task_Intervene
 Gateway_Parts -->|Non| Task_WaitParts
 Task_WaitParts --> Task_Budget
 Task_Budget --> Gateway_Budget
 Gateway_Budget -->|Oui| Task_Order
 Gateway_Budget -->|Non| Task_WaitDenied
 Task_Order --> Task_Receive
 Task_Receive --> Gateway_Supply
 Gateway_Supply -->|Oui| Task_Intervene
 Gateway_Supply -->|Non| Task_WaitDenied
 Task_WaitDenied --> Task_Review
 Task_Intervene --> Task_ReviewReport
 Task_ReviewReport --> Gateway_ControlOK
 Gateway_ControlOK -->|Non| Task_DiagnoseAgain
 Task_DiagnoseAgain --> Task_Reopen
 Task_Reopen --> Task_Assign
 Gateway_ControlOK -->|Oui| Task_Close
 Task_Close --> Task_Feedback
 Task_Feedback --> EndEvent_Closed
 Gateway_MonitorTrigger -->|Oui| Task_Report
 Gateway_MonitorTrigger -->|Non| Event_NextObservation
 Event_NextObservation --> Task_Monitor
```

Le diagramme est une vue fonctionnelle simplifiée ; le fichier BPMN 2.0 avec DI est fourni séparément. Le module Planning existe sur main ; la réservation de stock reste manuelle et la commande fournisseur simulée. Le précédent rendu a été importé par Omar sans avertissement ; une nouvelle ouverture sur ce SHA et la validation métier restent nécessaires.

## Finitions du 18/12 — suite à la revue Omar 11132

Le début temporisé préventif rejoint directement la qualification de priorité et l’assignation par le responsable (sans imposer un diagnostic IA). La surveillance ne crée un signalement que si une anomalie ou une échéance est détectée ; sinon le flux attend le prochain contrôle, dont la durée P1D est illustrative dans ce modèle non exécutable. Le contrôle final se nomme « Réception conforme ? » : l’approbation budgétaire reste une porte distincte. Le Mermaid consolidé reprend exactement les nœuds, couloirs et flux du BPMN. Les tracés DI sont orthogonaux, avec contrôle géométrique de non-traversée des autres formes (51 flux) ; cela ne prouve pas l’absence de croisement entre flux ni la lisibilité finale dans un modeleur.

## Point Jira et validation attendue

RCS-30 est lié comme doublon à RCS-36, qui est indiqué Done avec le libellé « [DOUBLON — NE PAS UTILISER] ». Ne pas déplacer le travail ni fermer RCS-30 sur cette seule base : conserver RCS-30 comme ticket de suivi jusqu'à clarification par l'équipe. Le critère de RCS-30 reste « BPMN validé avec entrées/sorties et cas exceptionnels ».

À demander au binôme Omar et au relecteur Elias :
1. Confirmer le parcours métier et les couloirs.
2. Confirmer l'intégration du module Planning et sa recette hébergée.
3. Confirmer les règles de stock, réservation, approvisionnement simulé et contrôle après intervention.
4. Valider les exceptions et le rendu du fichier BPMN 2.0 fourni.

**État honnête :** le processus est consolidé et documenté avec les règles UX-04 existantes ; la validation collective et le contrôle visuel du BPMN natif restent à obtenir. Aucun déploiement ni test supplémentaire n'est revendiqué ici.
