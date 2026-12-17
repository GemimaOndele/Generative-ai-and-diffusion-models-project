# RCS-66 — Revue RGPD, licences, sécurité et fausses alertes

Responsable : Aminata. État : revue documentaire ; validation juridique, DPO et métier non revendiquée.

## Périmètre et décisions prudentes
- Données patient et données de santé identifiantes exclues du dépôt, prompts, jeux de démonstration et services externes.
- Utiliser uniquement des données synthétiques ou publiques dont les droits sont vérifiés.
- L'IA fournit des signaux/explications d'aide à la décision : aucune commande machine, prescription, décision clinique ou remise en service autonome.
- Toute alerte reste candidate jusqu'à qualification humaine. Source absente/contradictoire ou confiance insuffisante : abstention/escalade.
- La rétention de 30 jours est une hypothèse non approuvée ; ne pas la présenter comme une durée décidée.

## Matrice de risques et contrôles
| Risque | Personnes touchées | Contrôle/test attendu | État / action |
|---|---|---|---|
| PII ou donnée patient dans prompt/log | patient, établissement | exclusion, minimisation, cas négatif synthétique T10, inspection logs/dépôt | validation métier de confidentialité encore requise |
| Injection indirecte RAG | utilisateurs, établissement | séparation instructions/contenu, allowlist, T09 hostile, absence de fuite/action | revue indépendante du test |
| Rôle falsifié / accès inter-service | établissement, techniciens | auth serveur, deny-by-default, scope service/rôle, 401/403 et test inter-comptes | preuve distante et révocation à confirmer |
| Accès média privé indu | utilisateurs | accès lié au compte/service/état, test négatif inter-compte | politique de conservation à vérifier |
| Faux positif / faux négatif | technicien, établissement | séparer signal, gravité, confiance et validation ; matrice FP/FN sur cas gelés | seuils et performance non validés médicalement |
| Hallucination / citation inventée | technicien | RAG sourcé, T07 source absente, T08 contradiction, vérification des citations | évaluation qualité à réaliser |
| Licence/provenance inconnue | équipe, établissement | manifeste dataset/modèle/document/média : source, version, licence, restrictions | actifs non documentés à exclure jusqu'à vérification |
| Secret dans Git/log | équipe, établissement | secrets dans gestionnaire dédié, scan et inspection | contrôle périodique |
| Conservation excessive | personnes concernées | durée approuvée, suppression vérifiable | décision responsable requise |

## Checklist de clôture
1. Inventorier tous les jeux, modèles, embeddings, documents et médias effectivement utilisés.
2. Pour chaque actif : source, version/date, licence, attribution, restrictions de redistribution et responsable.
3. Vérifier absence de données patient/identifiants directs ou indirects.
4. Vérifier logs : aucun prompt/réponse brute, secret, identifiant patient ou trace_id individuel dans le dépôt.
5. Tester authentification/autorisation côté serveur, refus 401/403, isolation inter-service, révocation, accès média privé et refus d'action machine/achat.
6. Définir finalité, base légale, responsable, durée, droits et suppression si des données personnelles sont envisagées.
7. Évaluer avec le DPO/référent la nécessité d'une AIPD si un traitement personnel à risque est envisagé.
8. Documenter faux positifs/négatifs : version, jeu, cas, vérité terrain validée, prédiction, seuil, résultat, décision humaine et motif.

## Références canoniques
- docs/11_cartographie_risques_biais.md
- governance/risk_register.csv (registre canonique, ne pas créer un doublon)
- docs/91_rcs_ux04_assignation_interventions.md
- tests/test_rcs_demo_api.py
- RCS-84 pour l'audit éthique TP05.

Conclusion : plusieurs garde-fous sont documentés, mais cela ne démontre pas une conformité réglementaire complète. Avant clôture : manifeste de licences des actifs utilisés, preuve traçable confidentialité/injection, politique de conservation décidée, matrice route-identité-scope-refus et revue indépendante/métier.

## Vérification des fiches de gouvernance (17/12/2026)
La revue des artefacts versionnés montre que la preuve de licence n'est pas encore suffisante pour clôturer l'audit :
- `governance/model_registry.csv` ne contient que son en-tête : aucune combinaison modèle/version/dataset/config effectivement testée n'y est enregistrée.
- `governance/rcs88/dataset_card_D-001b.md` décrit les 10 cas TP04 comme « licence interne projet / à confirmer », avec `droits_verifies=false` et un gel collectif non réalisé.
- Les fiches D-002 et D-003 indiquent la licence « à vérifier » et des sources encore ND.
- Les fiches mono-LLM et multi-LLM indiquent que les modèles A/B, leurs licences et droits d'usage ne sont pas encore vérifiés.
- `config/tp04_models.example.json` est un gabarit vide : fournisseurs, noms, versions, licences, régions et politiques de rétention doivent être renseignés dans une configuration contrôlée avant tout appel réel. Les appels payants sont désactivés par défaut.

**Décision de prudence :** ne pas déclarer la revue de licences terminée et ne pas activer de modèle fournisseur réel tant que l'inventaire exact, les conditions d'utilisation, la région, la rétention et les droits de transfert ne sont pas vérifiés et approuvés. Cette vérification documentaire ne constitue ni un avis juridique ni une certification RGPD/AI Act.
