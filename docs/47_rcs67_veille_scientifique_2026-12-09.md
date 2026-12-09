# RCS-67 — Complément de veille scientifique (09/12/2026)

> **Nature de la revue :** lecture ciblée des résumés, pages éditeur et passages méthodologiques accessibles le 09/12/2026. Ce complément ne prétend pas remplacer une lecture intégrale ni une reproduction expérimentale. Les résultats publiés ci-dessous sont ceux des auteurs, pas des résultats RoboCare Sentinel.

## 1. Routage Multi-LLM : arbitrage qualité / coût

### V-09 — RouteLLM: Learning to Route LLMs with Preference Data

- **Référence :** Isaac Ong et al., ICLR 2025.
- **Source primaire :** https://proceedings.iclr.cc/paper_files/paper/2025/file/5503a7c69d48a2f86fc00b3dc09de686-Paper-Conference.pdf
- **Date de publication :** ICLR 2025 ; **consultation du résumé et de l'introduction :** 2026-12-09.
- **Constat rapporté par les auteurs :** un routeur appris à partir de préférences humaines choisit entre un modèle fort et un modèle moins coûteux. Les évaluations publiées annoncent une réduction de coût supérieure à 2× sans dégradation substantielle de qualité sur leurs benchmarks.
- **Limites pour RoboCare :** ce résultat ne constitue ni une garantie pour nos modèles A/B, ni une preuve sur les cas documentaires biomédicaux. Le routeur dépend de données de préférence et d'un protocole d'évaluation ; les modèles, prix, licences, régions et seuils doivent être ceux réellement autorisés dans le projet.
- **Conséquence proposée :** garder le routing comme hypothèse à tester face au mono-A et au mono-B sur exactement les mêmes cas gelés ; comparer qualité/citations/abstention, coût complet, nombre d'appels et latence. Ne pas importer le facteur « 2× » dans le business case RCS-65 ou la synthèse RCS-85.
- **ADR liés :** ADR-003, ADR-004, ADR-009.

### V-10 — RouterEval: A Comprehensive Benchmark for Routing LLMs

- **Référence :** Zhongzhan Huang et al., Findings of EMNLP 2025, pp. 3860–3887.
- **Source primaire :** https://aclanthology.org/2025.findings-emnlp.208/
- **Date de publication :** 4–9 novembre 2025 ; **consultation du résumé et des sections introductives :** 2026-12-09.
- **Constat rapporté par les auteurs :** le benchmark agrège plus de 200 millions d'enregistrements de performance sur 12 évaluations et plus de 8 500 modèles. Les auteurs décrivent un effet de montée en capacité au niveau du pool lorsque le routeur est performant.
- **Limite méthodologique importante :** les auteurs précisent que leur analyse initiale privilégie la performance des benchmarks et ne prend pas en compte certains objectifs comme le coût de calcul ou le taux d'hallucination. Le volume du benchmark ne rend donc pas ses résultats directement transférables à notre cas d'usage.
- **Conséquence proposée :** notre protocole doit expliciter la fonction d'objectif du routeur et ne pas optimiser uniquement l'exactitude agrégée. Ajouter des résultats par type de cas, abstention correcte, fidélité des citations, appels et coût ; conserver les cas de stress comme garde-fous.
- **ADR liés :** ADR-004, ADR-008, ADR-009.

## 2. Green AI : limites de mesure et comparabilité

### V-11 — Generative AI: Environmental Issues and Challenges

- **Référence :** Arcep avec le Pôle d'expertise de la régulation numérique (PEReN), rapport, mai 2026.
- **Source primaire :** https://www.arcep.fr/uploads/tx_gspublication/report-generative-AI-environmental-issues_may2026.pdf
- **Date du rapport :** mai 2026 ; **consultation du résumé exécutif et du plan :** 2026-12-09.
- **Constat rapporté :** le rapport distingue les composantes d'infrastructure (centres de données, réseaux, terminaux) et les phases d'entraînement et d'inférence. Il souligne le manque d'informations environnementales publiées et le besoin de méthodes robustes, multi-critères et harmonisées. Il décrit notamment la montée de l'impact de l'inférence avec la diffusion des usages.
- **Limites pour notre mesure :** une mesure CodeCarbon locale ne couvre pas automatiquement l'infrastructure distante, le réseau, la fabrication des équipements ni le cycle de vie complet. Une valeur locale ne doit pas être présentée comme l'empreinte totale d'une requête API.
- **Conséquence proposée :** dans RCS-82/RCS-85, conserver une frontière explicite (local CPU/GPU, API distante non observée, hybride), séparer énergie mesurée/estimée/ND, documenter matériel, durée, intensité carbone, PUE si utilisé et incertitudes. Ne pas convertir des tokens ou une facture en énergie sans facteur sourcé.
- **ADR liés :** ADR-002, ADR-009.

## 3. Synthèse applicable au projet

| Sujet | Ce que la littérature apporte | Application RoboCare | Ce qui reste non démontré |
|---|---|---|---|
| Routing | Arbitrage qualité/coût possible sous protocole explicite | Comparer mono-A, mono-B et routing/cascade sur un jeu commun | Gain de coût ou qualité sur notre corpus |
| Benchmark du routeur | Nécessité d'évaluer le routeur et son pool, pas seulement les LLM isolés | Rapporter métriques par cas et par dimension de risque | Généralisation hors des cas évalués |
| Green AI | Mesure multi-composants et multi-phases, incertitude élevée | Déclarer la frontière de mesure et la provenance | Énergie/CO₂e total par tâche |
| Gouvernance | Les résultats externes ne remplacent pas les preuves locales | Conserver les statuts ND tant que l'expérience n'est pas exécutée | GO scientifique, financier ou opérationnel |

### Actions proposées pour les tickets

1. **RCS-77 / RCS-81 :** geler collectivement les cas et la grille avant comparaison ; mesurer le routing contre les baselines sans réutiliser de chiffres de publications.
2. **RCS-82 / RCS-85 :** ne renseigner le coût par succès qu'avec traces, tarifs datés et dénominateur de succès positif ; garder les émissions distantes ND si elles ne sont pas observées.
3. **RCS-88 :** compléter les fiches modèles avec versions, limites, conditions d'évaluation et résultats par sous-groupe autorisé ; aucun résultat de biais ne peut être déduit des articles seuls.
4. **RCS-65 :** les facteurs d'économie publiés ne sont pas des hypothèses financières du projet ; toute hypothèse de scénario doit être sourcée, datée et soumise à revue.
5. **ADR-004 / ADR-009 :** maintenir le routage comme hypothèse expérimentale et le plafond de coût comme décision humaine à ratifier.

## 4. Statut de cette contribution

- Trois références primaires ajoutées à la veille documentaire.
- Résumés et sections introductives consultés le 09/12/2026 ; les lectures intégrales et reproductions ne sont pas revendiquées.
- Aucun chiffre expérimental RoboCare, résultat clinique, économie, émission ou conclusion de conformité n'est ajouté.
- Décision scientifique du projet : **ND / À TESTER** jusqu'à exécution et revue des protocoles locaux.

