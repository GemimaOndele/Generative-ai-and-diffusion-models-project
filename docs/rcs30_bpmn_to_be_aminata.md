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
