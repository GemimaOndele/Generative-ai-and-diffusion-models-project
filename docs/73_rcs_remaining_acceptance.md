# Qualification et recette restante — version du 9 décembre 2026

## Périmètres
GO pour démonstration académique contrôlée. Pas de revendication d'usage clinique ni commercial opérationnel. L'outil de maintenance administrative et une fonction de surveillance influençant l'usage d'un dispositif critique doivent faire l'objet d'une analyse de finalité distincte. Référence officielle : MDCG 2019-11 rev.1, juin 2025, https://health.ec.europa.eu/latest-updates/update-mdcg-2019-11-rev1-qualification-and-classification-software-regulation-eu-2017745-and-2025-06-17_en . Ce dossier n'est pas une décision réglementaire.

## Critères d'acceptation
| Lot | Preuve attendue | Décision |
|---|---|---|
| Multimodal | données appariées d'un même équipement, horodatage, labels d'état et de panne validés, split par équipement, délai d'anticipation, taux de fausses alertes, rappel, calibration, latence | yVent et MIMII séparés; pas de fusion artificielle |
| Voix | microphone physique Chrome/Edge, dictée avec pause, reprise après lecture, coupure, refus de permission, aucune donnée confidentielle | recette navigateur simulée distincte de l'écoute réelle |
| Alertes | quatre signatures reconnues, volume réglable, acquittement, test à distance d'écoute normale | pas de remplacement d'alarme clinique, pas de test à volume dangereux |
| Green AI | compteur électrique calibré ou mesure RAPL/powercap sur machine instrumentée, durée, périmètre, charge et répétitions | estimation séparée |
| Préférences | chaque scénario annoté par au moins trois comptes, vérifier les personnes indépendantes, revue des labels, test hors scénario, aucune mise à jour automatique | export existant et prototype de reward learning hors ligne, pas de RLHF |
| Vidéo | licence et droits à l'image, revue visuelle, absence de données patients/logos sensibles, fichier compressé, SHA-256, lecture native, crédit, pause/accessibilité | candidats Pexels ci-dessous; aucun média nouveau publié avant revue |
| Paiement | compte Stripe sandbox, clé restreinte test, achat fictif approuvé, validation provider, aucune transaction réelle; avant live webhooks, idempotence, contrat et autorisation | adaptateur test seulement |
| Qualification | finalité et analyse réglementaire, analyse de risques, cybersécurité et IAM, preuve validation scientifique, données et licences, reprise après incident, contractualisation | décision externe requise |

## Vidéo d'accueil
Sources illustratives à examiner (MART PRODUCTION, licence Pexels, https://www.pexels.com/license/):
- https://www.pexels.com/video/a-male-doctor-and-sonographer-in-their-uniform-7089603/
- https://www.pexels.com/video/medical-professionals-reviewing-the-test-results-7088954/
Ne pas présenter les personnes comme clients ni partenaires de RoboCare. Ne pas utiliser ces clips pour entraîner l'IA. Préférer une version horizontale sans patient identifiable, ni marque, avec texte « Scène illustrative ». Autoplay muet et son sur consentement (contrainte navigateur). Le téléchargement n'a pas été vérifié ; les sources ne sont pas intégrées.

## Apprentissage des préférences
`python experiments/preference_reward_model.py --self-test` : optimisation logistique par paires sur votes générés explicitement pour le test, aucune écriture en base.
`python experiments/preference_reward_model.py --human-export robocare-preferences.json` : vérifie la version et les candidats, refuse corpus incomplet ou moins de trois votes décisifs par scénario, réserve deux scénarios à l'évaluation. Les huit paires sont des exemples préparés, pas des sorties réelles du LLM. Ce modèle de récompense rudimentaire n'est pas un RLHF ni une preuve de généralisation. La petite taille du corpus impose une revue et un corpus de test supplémentaire avant toute optimisation de politique.
