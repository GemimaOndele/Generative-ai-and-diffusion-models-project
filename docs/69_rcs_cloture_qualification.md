# Qualification et clôture de la version de démonstration — 9 décembre 2026

**GO pour démonstration académique contrôlée uniquement. NO-GO pour surveillance clinique, décision autonome sur un équipement, vente comme dispositif médical validé ou paiement réel.**

- PostgreSQL Neon Free, 14 tables après les migrations v2/v3, rôle applicatif restreint. Réouverture et concurrence testées sur PostgreSQL 16 en CI. Ancien SQLite éphémère non migré. Comptes/invitations dynamiques et sessions temporaires.
- Deux modèles CPU quantifiés, un processus actif. Le modèle principal reste utilisé pour le contexte biomédical ; SmolLM2 est limité à quatre formulations anglaises de présentation. Recette CI : 2 417,7 ms / 1 947,8 ms sur deux requêtes différentes, non comparables à un benchmark de qualité.
- Render : relevé 03:34–04:00 UTC du 09/12/2026, RAM maximale observée 273 203 200 octets, limite 536 870 900 ; CPU maximal observé 0,11221493 vCPU, limite 0,15 vCPU. Fenêtre de 7 à 8 échantillons de 60 s après le démarrage du modèle principal. Pas une mesure de charge soutenue, de coût complet ni de kWh.
- FDA : signalements agrégés, non taux de panne. RWTH 10.18154/RWTH-2026-06634, données sur mannequin, archive non obtenue. Mobiusi Real-Time-Emergency-Equipment-Monitoring : 5 entrées de métadonnées et licence CC BY-NC-SA 4.0, non retenue pour la commercialisation. Le rejeu et les baselines synthétiques ne démontrent pas un horizon réel en heures/jours.
- Feedback : huit paires de réponses préparées, choix explicite A/B/équivalentes, un vote par compte et scénario, export agrégé sans identité réservé à l'administrateur. Aucun apprentissage automatique sur les conversations. Aucun vote humain ni entraînement RLHF revendiqué au moment de la migration ; le corpus devra être annoté et revu.
- Média d'accueil existant conservé ; nouvelles scènes non contrôlées visuellement et juridiquement. Pas de paiement ou fournisseur réel. Play Store hors périmètre.
- Validation physique des quatre alertes, du microphone, de la conversation et des neuf comptes : non remplaçable par Chromium simulé. Prévoir recette sur appareils et en environnement de démonstration avec les utilisateurs.
- Conditions de qualification commerciale : finalité définie, analyse réglementaire et des risques, validation des données et des modèles, sécurité/IAM et accès, sauvegarde indépendante et test de reprise, validation humaine, revue des licences, fournisseur de paiement et cadre contractuel. Aucune certification ni conformité réglementaire revendiquée.

Les tickets concernés restent ouverts lorsqu'une preuve externe manque. Aucun forfait payant ni donnée patient.

## Relevé du second déploiement
Render LIVE cbc2e098 le 09/12 à 04:48:52 CET ; générations de démarrage LFM2 et SmolLM2 observées à 04:49:01 et 04:49:09 CET. Pic sur cinq échantillons de 30 secondes : 516 120 580 / 536 870 900 octets (96,1 %), CPU 0,15 / 0,15 vCPU. Marge faible, aucune garantie de charge. Le nouveau garde-fou évacue au mieux le cache des poids inactifs, et refuse le modèle secondaire si un budget cgroup-v2 mesurable est inférieur à 220 Mio après arrêt de l'autre moteur. Il revient au modèle principal ; cette heuristique n'est pas une garantie contre les OOM. La mesure d'énergie n'est pas possible sans puissance réelle ou modèle de consommation calibré.
