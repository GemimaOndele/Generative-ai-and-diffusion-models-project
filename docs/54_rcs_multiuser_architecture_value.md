# RoboCare Sentinel — Architecture cible, contrôle des données et valeur métier

05/12/2026 — spécification candidate, revue métier et technique requise. Projet d'un mois ; soutenance annoncée vendredi 18/12/2026, 15h15–19h30 ; durée individuelle indicative 15 min à confirmer. Supports du cours du 05/12 attendus.

## Périmètre
Assistance au cycle de vie des équipements biomédicaux : signalement, qualification, intervention, disponibilité, décision de remplacement, coûts et traçabilité. Familles candidates : IRM, CT, radiographie, échographie, incubateurs, ventilateurs, pompes et moniteurs. Aucun diagnostic clinique, pilotage de machine, achat automatique ni collecte patient. AI4I est un proxy industriel non médical.

## Acteurs et permissions cibles
| Acteur | Vue et actions autorisables | Interdits par défaut |
|---|---|---|
| Médecin, manipulateur, sage-femme | Parc du service, signalement, suivi | Validation technique, budget, autres services |
| Technicien biomédical | Qualification, documentation, intervention, historique | Achat, décision clinique |
| Responsable biomédical | Priorisation, validation technique, proposition remplacement | Achat automatique, identité IT |
| Finance/direction habilitée | Agrégats, budget, arbitrage dans délégation | Modification diagnostic technique |
| Achats | Devis/commandes après validation budgétaire | Contournement des approbations |
| Fournisseur | Dossier explicitement assigné, devis/statut autorisé | Accès global, données internes |
| Administrateur IT | Identités, rôles, configuration et exploitation | Validation métier par défaut |

Signalement → qualification → validation technique → réparation et contrôle ou demande de remplacement → arbitrage financier → achats/devis → réception et historique. Processus à valider localement. RBAC + scope établissement/service/équipement et contrôle objet côté serveur ; refus par défaut ; séparation des responsabilités. Un développeur n'est pas automatiquement administrateur. UI seule ≠ autorisation. Le module de politique local proposé dans la PR de rôle ne constitue pas un système d'authentification.

## Contrôle intelligent des données
| Étape | Contrôle | Réaction |
|---|---|---|
| Bronze | droit, version, provenance, SHA-256, format | refus si non autorisé |
| Silver | schéma, unité, valeurs manquantes, doublons, cohérence | quarantaine ; ND si inconnu |
| Gold | splits indépendants, labels sourcés, temporalité | bloquer fuite et évaluation invalide |
| J1 | baseline/diffusion, qualité et dérive | alerte candidate ou abstention |
| J2/RAG | sources autorisées, filtrage, citation, injection | refus/escale humaine, budget borné |
| Sortie | contrat, rôle, état workflow | refus action illicite, audit |
Existant : validation AI4I, hash, déduplication et rejets ; à étendre par modalité. UDI n'est pas le temps. Une valeur anormale peut être une panne ou une erreur de capteur ; pas de diagnostic automatique.

## Choix d'architecture
Monolithe modulaire métier avec moteur d'inférence isolé sur réseau privé ; éviter microservices complets sur un mois. Interfaces par modules : identités, inventaire, ingestion, alertes/interventions, J1/J2, achats/FinOps, observabilité.
- HTML/JS et Streamlit existants : rapidité du POC ; React envisageable pour UI riche, pas revendiqué.
- Python/FastAPI cible TP08 : intégration IA, contrats typés ; Django pertinent si administration/ORM/authentification deviennent prioritaires.
- SQLite V1 canonique ; PostgreSQL cible pour concurrence et gouvernance, migration à tester.
- Compose/Ollama local CPU à évaluer ; GPU/vLLM optionnel si autorisé ; aucune dépense implicite.
- Diffusion J1 : génération/reconstruction sur signaux adaptés, comparée à baseline ; J2 : mono A/B vs routage/cascade, RAG et citations. Choix fondé sur qualité, coût, latence, droits, mémoire, spécialisation ; pas de supériorité présumée.

## Exploitation et valeur
SLI = indicateur mesuré (p95, disponibilité, taux de succès métier) ; SLO = objectif interne proposé et mesurable ; SLA = engagement contractuel, absent du POC. Proposer 95 % de réponses J2 en moins de 8 s sur workload défini, à ratifier avant mesures ; pas de SLA ni SLO déclaré atteint. Qualité, confidentialité, refus et validation humaine prioritaires. Traces minimisées, modèles/version, provenance, budget, énergie locale estimée ; distant ND.
Risques : accès inter-service, injection RAG, fuite, faux positifs/négatifs, drift, coûts, indisponibilité. Tests négatifs, contrôles côté serveur, secrets hors Git, réseau privé, procédure de reprise et revue humaine. ROI à trois scénarios (temps gagné, indisponibilité évitée, coût complet) : hypothèses sourcées, pas de gain inventé. FinOps : coût par tâche réussie ; Green IT : consommation/empreinte de l'infrastructure ; Green AI : coût énergétique du modèle, frontières explicites.

## Démonstration du 18/12
POC = faisabilité ; prototype = parcours interactif ; MVP = fonctionnalités minimales utiles et testées ; production = exploitation autorisée, IAM, sauvegardes, sécurité et SLO validés. Cible académique : MVP local contrôlé et preuves J1/J2, non production clinique. Prioriser un parcours signalement/qualification/intervention/historique, contrôle de données et refus ; extensions achats/fournisseur et multi-sources selon capacité.
15 min indicatives : 2 contexte/valeur ; 3 architecture et choix ; 4 démo contrôle/IA/acteurs ; 3 monitoring/sécurité/FinOps ; 2 résultats/limites ; 1 décision/roadmap. Ajuster après réception slides.
Références : RCS-21/30/31/38/40/43/49/54/66/68/89/90/91/95. Les responsables existants sont conservés.
