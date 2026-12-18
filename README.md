<div align="center">

<img src="docs/assets/robocare-hero-animated.svg" alt="Bannière holographique animée RoboCare Sentinel : équipement biomédical stylisé en perspective, visualisations IA et signaux lumineux" width="100%" />

# 🩺 RoboCare Sentinel
### AI-assisted medical equipment maintenance · Projet fil rouge ECE Paris

**MSc2 Artificial Intelligence** · **Prototype de recherche et d'application web**

[📋 Jira / Backlog](https://gemimakerenondelepourou.atlassian.net/jira/software/projects/RCS/boards/1/backlog) · [🔀 Pull Requests](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pulls) · [🧭 Guide d'équipe](CONTRIBUTING.md) · [🧪 Prototype web (PR #8)](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/8)

`🧩 Application web` · `🧠 Diffusion & anomaly detection` · `🤝 Multi-LLM & RAG` · `🌱 Green AI / FinOps` · `🛡️ Human-in-the-loop`

</div>

> [!IMPORTANT]
> **Projet pédagogique en développement — pas un dispositif médical validé.** Les données industrielles ou fictives ne prouvent aucune efficacité hospitalière. L'IA ne diagnostique aucun patient, ne commande aucune machine et ne remplace jamais le technicien biomédical habilité.


> Actualisation 18/12/2026 : voir [gel de coordination et preuves](docs/rcs_final_coordination_2026-12-18.md). Le corpus canonique contient dix cas fictifs gelés par coordination, utilisables uniquement en démo ; manifeste collectif et validation live toujours bloqués. Les anciens résultats portent sur des corpus historiques distincts.

## ✨ Le projet en une minute

**RoboCare Sentinel** vise à développer une **plateforme web d'aide à la maintenance biomédicale** qui rassemble des données techniques autorisées, détecte expérimentalement des anomalies, facilite l'analyse de documents et présente les informations nécessaires à une **décision humaine traçable**.

La **famille pilote de machines**, l'accès aux données et les choix définitifs des modèles sont **encore à valider collectivement**. Les scénarios fictifs servent exclusivement au développement et à la démonstration.

<div align="center">
<img src="docs/assets/architecture.svg" alt="Schéma de l'architecture cible : sources autorisées, contrôle de qualité, IA diffusion et Multi-LLM, application, validation par technicien et monitoring transversal" width="100%" />
</div>

### 🧭 Quatre volets de monitoring prévus

| Vue | Objectif métier | État |
|:---|:---|:---|
| 🏥 **Parc équipements** | Inventaire, familles, statut et historique | Prototype fictif en [PR #8](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/8) |
| 📈 **Données & anomalies** | Qualité d'entrée, alertes, faux positifs/négatifs, dérive | Prototype fictif ; aucune métrique médicale validée |
| 🧰 **Maintenance & interventions** | Revue technicien, décisions et interventions tracées | Parcours fictif ; aucune action sur machine |
| 🌿 **Plateforme & Green AI** | Versions, qualité, latence, budget, coût humain, CodeCarbon local | Contrats préparés ; mesures réelles **ND** |

**Démonstration locale du prototype (branche PR #8, pas encore fusionnée)** :
`python -m http.server 8000`, puis ouvrir `http://localhost:8000/frontend/monitoring/`.

## 🔬 Deux jalons scientifiques, trois consignes pédagogiques

| Module | Séance | Ce qu'il faut démontrer | Préparation dans GitHub |
|:---|:---|:---|:---|
| **C3 · GenAI / diffusion** | **60 min** | 8–10 cas gelés, modèle de diffusion véritable, comparaison à une baseline, erreur analysée | [PR #2](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/2) et [PR #7](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/7) |
| **TP04 · Multi-LLM** | **120 min + 30 min facultatives** | Mono-A / mono-B / V2 (routing ou cascade) sur les mêmes 10 cas dont 4 stress, citations et mesures | [PR #2](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/2), [PR #9](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/9) |
| **TP05 · FinOps, Green AI & Éthique** | **90 min**, *complément de J2* | Coût par tâche réussie, énergie/CO₂e avec frontières claires, ≥3 risques éthiques et ≥1 test tracé | [Rapport TP05](docs/06_tp05_finops_green_ethique.md) · [Mesures TP05](experiments/results/tp05_mesures.csv) · [PR #3](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/3), [PR #5](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/5), [PR #9](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/9) |

**TP05 ne crée pas de troisième jalon.** Un mock ne démontre pas les performances d'un LLM, un simple bruitage n'atteste pas l'apprentissage d'une diffusion et **CodeCarbon exécuté localement ne mesure pas l'énergie des serveurs LLM distants**.

## 🧩 Architecture technique et traçabilité

- **Données** : Python, collecte/qualité, sources sous licence, manifest et *dataset cards* ; modélisation MCD/MLD avec **JMerise** avant implémentation SQL.
- **IA J1** : baseline ML et véritable modèle génératif à comparer sur un jeu de test séparé.
- **IA J2** : documentation autorisée → RAG → LLM A/B → routeur/cascade → citations, refus et validation humaine.
- **Web** : prototype HTML/CSS/JavaScript à quatre vues et **API locale Python/SQLite de validation d'alertes fictives (PR #8)**, sans authentification réelle ; intégration dans la future architecture métier encore à valider.
- **Observabilité dès le début** : `trace_id`, `run_id`, version modèle/dataset/prompt/code, erreurs, p95, métriques, coûts, effort humain, risques/biais et énergie locale estimée si mesurable.
- **Gouvernance** : registre de décisions, cartographie probabilité × impact, fiches modèles/données, revues, suivi FinOps et politique de rollback.

Ces composants sont **cibles ou en cours de développement**, pas un système hospitalier déjà déployé.

### 🧪 TP04 — orchestrateur Multi-LLM (RCS-75)

L'implémentation est désormais dans `src/` uniquement : `src/orchestrator.py` (mono-A, mono-B, routing et cascade bornée), `src/model_config.py` (identité A/B, licence, droits, budget), `src/scoring.py`, `src/run_benchmark.py`, avec un seul `tests/` et un seul `data/`. Les dix cas pédagogiques proposés sont dans `experiments/tp04_cases.jsonl` ; `experiments/test_cases.jsonl` reste vide, conformément au contrat du socle.

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
python -m src.run_benchmark --mode demo --cases experiments/tp04_cases.jsonl --out experiments/results/tp04_demo
```

Le mode démo valide l'orchestration (clients simulés), **jamais la qualité des LLM**. Aucun appel live n'est lancé sans configuration validée (modèle/version/fournisseur/licence/région/rétention/budget) ; voir [l'architecture TP04](docs/05_tp04_architecture_v2.md), le [benchmark](docs/05_tp04_benchmark.md) et le [manifeste de données](data/manifest.md). Les cas et évaluations [RCS-81](https://gemimakerenondelepourou.atlassian.net/browse/RCS-81) ne sont **pas gelés collectivement** ; les exécutions locales d'Omar restent des vérifications logicielles, pas une preuve scientifique.

### 🧭 Gouvernance — registres ADR et risques (RCS-18)

Le [registre documentaire](docs/registre_decisions_risques.md) est la source unique : décisions ADR (statut, propriétaire, date réelle) et risques cotés probabilité × gravité avec exposition initiale/résiduelle, déclencheurs, mitigation, propriétaire, reviewer, ticket et revue. La CLI valide le registre, exporte les deux vues opérationnelles et affiche la revue Sprint (escalades ≥ 12 ou gravité 5) :

```bash
python -m src.governance docs/registre_decisions_risques.md --export-dir governance --sprint-review --sprint S0
```

Les fichiers `governance/adr_register.csv` et `governance/risk_register.csv` sont générés, jamais ressaisis. La preuve [acceptance_rcs18.json](governance/acceptance_rcs18.json) vérifie les neuf critères Jira sur pièces : `python -m src.governance docs/registre_decisions_risques.md --export-dir governance --acceptance`. Exposition résiduelle et GO/NO-GO restent `ND` tant qu'une décision humaine n'est pas consignée en revue Sprint.

### 🧪 Smoke test mono-LLM déterministe (RCS-61)

Le workload défini est `experiments/rcs61_workload.jsonl` (cinq questions, identifiants uniques). La commande ci-dessous exécute deux fois le même workload avec un client déterministe, vérifie l'égalité des digests, puis écrit logs, latence locale, score observable et résumé :

```bash
python -m src.run_baseline_mono --cases experiments/rcs61_workload.jsonl --out experiments/results/rcs61_baseline_mono
```

Qualité LLM réelle, latence réseau, coût et CO₂e restent `ND` : ces fichiers valident l'orchestration logicielle, pas un modèle clinique.

Les cinq fixtures M01–M05 sont volontairement indépendantes : elles couvrent la logique mono, l'abstention et le refus, sans appel LLM. Elles ne sont ni les dix cas candidats RCS-77 (#37), ni le futur workload gelé RCS-81 (#9). Aucun classement entre stratégies ne peut être déduit de ces deux jeux distincts. La comparaison J2 exige les mêmes dix cas, une version et une empreinte approuvées en amont. Le code de détection règles/ML J1 relève de RCS-55 (#40), avec calibration train-only ; la comparaison industrielle reste portée par RCS-71 (#25). Les journaux de cette démo sont locaux et ne doivent pas contenir de données réelles.

### 📊 Comparaison des approches (RCS-22)

La [comparaison A/B/C](docs/03_comparaison_statuquo_reglesml_diffusion.md) couvre qualité, diversité, coût, limites et faisabilité, avec un choix **provisoire** (B règles/ML comme référence, C diffusion en POC cadré, V2 routage à mesurer) et des hypothèses réfutables. La clarification J1/J2 impose des workloads et métriques séparés, des seuils gelés avant chaque campagne et rappelle que V2 n'est pas une optimisation directe du DDPM. La preuve d'acceptation vérifie **13 critères** (dont les champs du ticket Jira, la séparation J1/J2, le périmètre V2, la portée méthodologique et la séquence d'intégration #30/#36) et est versionnée dans [rcs22_acceptance.json](governance/rcs22_acceptance.json) :

```bash
python -m src.compare_approaches --acceptance --out governance/rcs22_acceptance.json
```

Les résultats historiques J1 de #25 sont exploratoires et documentés dans la fiche RCS-22. Les mesures confirmatoires restent `ND` jusqu'au gel et à la validation des protocoles distincts J1/J2.

### 🔬 Diffusion J1 — deux variantes contrôlées (RCS-57)

[`src/diffusion_adapter.py`](src/diffusion_adapter.py) fournit un mini-DDPM 1D déterministe (bibliothèque standard, ni GPU ni réseau) avec deux variantes ne différant que par le conditionnement temporel du débruiteur : `base` et `adapte`. Seeds, hyperparamètres, pertes par époque et mesures sont conservés dans [`experiments/results/rcs57_diffusion_variants.json`](experiments/results/rcs57_diffusion_variants.json) ; la preuve de reproductibilité est dans [`governance/rcs57_acceptance.json`](governance/rcs57_acceptance.json). Détails et commandes dans [la fiche RCS-57](docs/10_rcs57_diffusion_j1.md). Il s'agit d'un **smoke test synthétique** : aucun seuil de détection n'est gelé, aucune performance clinique n'est revendiquée, et le « V2 » TP04 reste une orchestration J2 sans lien avec ce DDPM.

## 👥 L'équipe

| Membre | Domaine de référence | Missions initiales / binômes |
|:---|:---|:---|
| **Gémima** | Coordination, cohérence métier–données, budget | Sprint 0 [RCS-17](https://gemimakerenondelepourou.atlassian.net/browse/RCS-17) · Monitoring [RCS-38](https://gemimakerenondelepourou.atlassian.net/browse/RCS-38) · Coût [RCS-90](https://gemimakerenondelepourou.atlassian.net/browse/RCS-90) |
| **Aminata** | Fonctionnel, cas de test, éthique | TP04 RCS-74 · Éthique RCS-84 · Binôme monitoring/biais |
| **Omar** | Data Engineering, JMerise, baselines, FinOps | Jira RCS-16 · Baseline RCS-71 · FinOps RCS-82 |
| **Elias** | Diffusion, LLM, évaluation des biais | Diffusion RCS-70 · Modèles A/B RCS-75 · Biais RCS-88 |
| **Ayoub** | Architecture, intégration, CI, monitoring | Socle GitHub RCS-46/48 · Versionnement RCS-87 · Traces RCS-89 |

**52 missions historiques validées**, complétées par les tâches pédagogiques et de gouvernance. Les nouvelles attributions RCS-81 à RCS-90 sont **à ratifier** ; chaque ticket précise responsable, binôme, relais et relecteur.

## 🚦 État réel du dépôt — 18 décembre 2026

Azure est l'environnement principal ; Render + Neon restent le secours. Le relevé opérationnel du 18/12 est consigné dans [l'addendum de coordination](docs/rcs_final_coordination_2026-12-18.md) : PR #56, #90, #91, #93 et #94 fusionnées dans `main`, HEAD `012dcc5` avec 52/52 workflows `push` réussis au contrôle du 18/12. Les preuves Azure de 9/9 jetons datent du 17/12 ; le message d'équipe du 18/12 rapporte à nouveau 9/9, tandis que le smoke post-redimensionnement documenté dans Jira couvre le compte administrateur. La reprise Azure de 18,522 s et la persistance PostgreSQL sont des preuves antérieures, pas un nouveau test post-resize.

L'audit historique des revues et branches reste disponible dans [docs/GITHUB_AUDIT_2026-11-21.md](docs/GITHUB_AUDIT_2026-11-21.md) ; il décrit un état antérieur.

Les PR #97 (RCS-96, pièces jointes) et #98 (RCS-68, traçabilité) sont ouvertes à la revue et non fusionnées à la date du présent commit. #97 est sortie du Draft : son périmètre est volontairement conservatoire, limité au retrait des formats PDF/DOCX non extraits et à la transparence de l'interface ; l'extraction PDF/DOCX est gelée comme limite et perspective, sans promesse d'implémentation. Les fichiers texte restent insérés uniquement après confirmation explicite ; aucun upload ni envoi automatique au LLM. CI #97 : 40/40 succès ; revue indépendante et recette navigateur restent à consigner. CI #98 : 33/33 workflows pull_request réussis sur le HEAD documentaire `8cf680e` au contrôle du 18/12. L'avis indépendant `COMMENTED` et les 47/47 check runs mentionnés dans cette relecture concernent l'ancien HEAD `07f4f8c` ; ils ne constituent pas une approbation formelle du HEAD `8cf680e`. Une revue formelle actualisée reste requise. Ces deux compteurs proviennent de vues GitHub distinctes et ne doivent pas être additionnés. Tout nouveau commit relance les contrôles. RCS-93 (charge Ollama) et RCS-94 (panne/reprise Ollama) restent non exécutés ; les preuves SQLite et reprise Azure ne les remplacent pas. Les benchmarks live Multi-LLM, qualité, coût, p95 et CO₂e restent ND. Aucun GO d'inférence live Azure ni GO clinique n'est donné.

### Preuves C3 — RCS-73

Les chemins historiques tests/cases.csv et experiments/results.csv sont des gabarits, non des résultats. Les preuves effectives sont dans [docs/03_preuve_technique.md](docs/03_preuve_technique.md), [experiments/j1_diffusion/](experiments/j1_diffusion/) et [governance/rcs70/](governance/rcs70/). Le gel prospectif RCS-69 reste attendu. Contributions : Elias diffusion, Omar baselines, Aminata cas et éthique, Ayoub publication/CI, Gémima coordination. Les références aux premières PR ci-dessous ou ci-dessus sont historiques.

## 🌐 Vitrine GitHub Pages — prête à publier après validation

Une page de présentation animée, responsive et accessible est préparée dans [`docs/index.html`](docs/index.html), avec [styles](docs/landing.css), [navigation](docs/landing.js) et visuels originaux. **Une copie autonome est désormais versionnée dans la branche [`gh-pages`](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/tree/gh-pages), sans dépendre de la fusion de PR #1.** La [vitrine GitHub Pages](https://gemimaondele.github.io/Generative-ai-and-diffusion-models-project/) est désormais publiée depuis `gh-pages / (root)` d'après la confirmation des paramètres GitHub. Elle reste une **présentation statique**, sans le backend local. La vitrine statique est distincte de l'application SaaS Azure.

- [Guide de publication GitHub Pages](docs/README_PAGES.md)
- [Paramètres About / Topics / Homepage proposés](.github/REPOSITORY_PROFILE.md)
- Prévisualisation locale après checkout de PR #1 : `python -m http.server 8000 --directory docs`.

## 🚀 Démarrer et contribuer

1. Se connecter au [projet Jira](https://gemimakerenondelepourou.atlassian.net/jira/software/projects/RCS/boards/1/backlog) et sélectionner son ticket RCS-XX (responsable/binôme/relecteur connus).
2. Examiner d'abord la [**PR #1 — socle commun**](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/1) : approuver ou demander des corrections. **Pas besoin de finir son propre code avant cette revue.**
3. Après fusion approuvée, synchroniser `main`, puis créer une **branche temporaire par ticket** : `feature/RCS-XX-sujet`, `experiment/RCS-XX-sujet`, `docs/RCS-XX-sujet`…
4. Écrire code **et tests**, citer ses sources/versions et ses risques, créer une PR et demander une revue à un autre membre. Une CI réussie ne dispense pas de la revue.
5. Une fois la PR fusionnée et vérifiée, **supprimer normalement la branche temporaire** si elle ne contient plus de travail non intégré. Conserver les versions stables par tags/releases et registre d'artefacts.

⚙️ Les règles complètes sont dans [CONTRIBUTING.md](CONTRIBUTING.md). L'éditeur **Cursor, VS Code ou autre** peut ouvrir le même dépôt et les mêmes branches.

### 📅 Proposition de Sprint 0 — à approuver, pas encore planifiée dans Jira

**Du lundi 23 novembre au dimanche 6 décembre 2026** (deux semaines de préparation compatible avec des semaines étudiantes chargées).

- **Réponse rapide des cinq membres** : accord sur le principe et créneaux possibles avant le **dimanche 22 novembre à 20 h** (Paris).
- **Réunion de lancement proposée** : **mardi 24 novembre à 20 h 30** (30 min, à décaler si nécessaire).
- **Suivi léger asynchrone** : chaque jeudi (26/11 et 03/12), par Jira/WhatsApp, sans imposer une réunion supplémentaire.
- **Revue proposée** : **dimanche 6 décembre à 18 h** (30 min).

Le groupe peut raccourcir, allonger ou décaler ces dates : aucune date n'est **validée** avant retour collectif, et le Sprint Jira reste **futur**.

## 📚 Documentation et conformité des données

Les documents collaboratifs **fiche d'équipe V5, bibliothèque V3.6 et cahier des charges V1.3** ont été reportés par la coordinatrice dans le **Drive partagé**. Ils complètent la documentation technique de GitHub, qui conserve les scripts, versions, preuves et Pull Requests.

**Sécurité :** aucun nom de patient, secret, rapport clinique non autorisé ni dataset sensible dans ce dépôt public. Des sources de maintenance industrielles/simulées doivent rester clairement identifiées comme non médicales. Les modèles et métriques n'ont pas de validation clinique.

**Ressources :** [CodeCarbon](https://docs.codecarbon.io/latest/) · [FinOps Foundation](https://www.finops.org/) · [Conventions GitHub](CONTRIBUTING.md).

<div align="center">

**RoboCare Sentinel · From data to dependable decisions, with a human in control.**

*ECE Paris · MSc2 AI · 2026–2027*

</div>

## Préparation des livrables Gémima — PR de rôle (05/12/2026)

- [Charte, compétences, accès et Sprint](docs/51_rcs_governance_coordination.md) — RCS-11/13/15/17.
- [Faisabilité des données et note C2](docs/52_rcs26_27_29_data_feasibility.md) — RCS-26/27/29 ; [cartographie conceptuelle des 46 entrées](planning/rcs26_source_mapping_v2_candidate.csv) (V2 candidate, pas une preuve d'ingestion).
- [Préparation des gels, traces, coûts et historique](docs/53_rcs_readiness_and_individual_evidence.md) — RCS-54/69/78/81/90.
- [Matrice de décision TP08](docs/50_rcs95_tp08_decision_preparation.md) — RCS-95 ; aucune inférence réelle ni GO présumé.
- Historique industriel local : `streamlit run src/rcs/ui/interventions_app.py --server.address 127.0.0.1` avec base AI4I POC autorisée (`RCS_DB`). Lecture seule, aucune commande machine, aucune base hospitalière. Test : `python -m unittest discover -s tests -p test_rcs54_intervention_history.py -v`.

Ces livrables sont préparés sur la branche permanente de gouvernance ; validation indépendante, données/gel et preuves de TP08 restent nécessaires.

- [Architecture multi-utilisateurs, valeur et contrôle des données](docs/54_rcs_multiuser_architecture_value.md) — cible MVP ; politique de référence `src/rcs/access_policy.py` et tests `tests/test_rcs_multiuser_policy.py`. Authentification et intégration serveur non démontrées. Soutenance annoncée le 18/12/2026, 15h15–19h30.
- [Recette MVP et critères de passage](docs/56_rcs_mvp_integration_and_release_gates.md) — contrôle qualité, workflow multi-utilisateurs isolé, historique, cas prospectifs J1/J2 non gelés. Exécuter les suites documentées avant revue.
- [Démonstration multi-utilisateurs et recette](docs/57_rcs_demo_api_and_operational_decisions.md) — API et interface loopback, jetons locaux éphémères, parcours fictifs et limites. Pas de service hospitalier ni de déploiement TP08 revendiqué.
- [Architecture AS BUILT / cible et frontières](docs/59_rcs43_architecture_as_built_target.md) — complément RCS-43 en revue.
- [Preuves DDPM réellement exécutées et analyse de l'échec](docs/58_rcs70_ci_execution_evidence.md) — RCS-70/72, deux rejeux synthétiques historiques, pas de gel prospectif ni validation biomédicale.
- [Décision de déploiement TP08](docs/deployment_decision.md) — parcours C constaté, A conditionnel ; [procédure de reprise](docs/incident_runbook.md) — à exécuter sur propre backend autorisé. Aucun GO d'inférence, mesure de charge ou reprise réelle revendiqué.
- [TP09 — Industrialisation, monitoring, optimisation et readiness](docs/industrialisation.md) — audit des acquis, dimensionnement, SLO candidats, protocole de charge/incident/rollback et comparaison avant/après ; preuves manquantes explicites.

- [Console publique unifiée — PR #57 et recette](docs/README_PAGES.md#extension-interactive-tp09--05122026) : source unique gh-pages, 10 modules/9 rôles, mode fictif sans inférence ni données réelles ; publication après revue.


## Accès aux deux applications — état vérifié du 05/12/2026

Les sections historiques ci-dessus documentent les versions antérieures et ne remplacent pas cette actualisation.

- **[Prototype interactif public](https://gemimaondele.github.io/Generative-ai-and-diffusion-models-project/platform/)** — PR #57–60 intégrées dans gh-pages, connexion simulée, neuf métiers, 3D schématique, achats/interventions, catalogue et lecteurs MIMII. [Disponibilité HTTPS vérifiée](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47569701443). Ne saisir aucune donnée personnelle.
- **[MVP local — PR #53](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/53)** — branche dev/governance-integration, [recette fonctionnelle](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47569271760). Authentification par jetons/invitations locaux, SQLite, rôles, sessions, API, AI4I et MIMII vérifiés. Démarrage reproductible : `python scripts/run_rcs_mvp.py --download-ai4i`, puis http://127.0.0.1:8765. Ne pas exposer ce serveur à Internet. Revue indépendante avant intégration main.
- **[RCS-90 : scénarios hypothétiques et coûts](docs/15_rcs90_budget_execution.md)** — `python -m tools.rcs90_scenarios` ; registres réels séparés, hypothèses non ratifiées.
- **[RCS-95 : décision de coordination](docs/50_rcs95_tp08_decision_preparation.md#7-dossier-consolidé-de-décision--05122026)** — NO-GO inférence TP08 faute de preuve live et topologie ratifiée ; pas de GO clinique ou de production.

La console publique n'est pas le serveur MVP. Aucune dépense, preuve de charge moteur, reprise d'inférence ou validation scientifique n'est présumée.

## Application locale — paquet Windows

Le fichier `Lancer_RoboCare.cmd` lance le MVP sur Windows avec Python 3.12 installé et télécharge AI4I depuis la source épinglée. Décompresser le ZIP généré par le workflow RCS — acquisition audiovisuelle et paquet MVP, puis double-cliquer sur ce lanceur. Ouvrir http://127.0.0.1:8765 et lire le jeton it_admin dans le fichier temporaire tokens.json indiqué dans la console. L'application n'est ni hébergée à distance ni installateur autonome. Ne pas exposer le serveur.

Le module d'inspection audiovisuelle lit un fichier sélectionné localement sans l'envoyer au serveur : image et audio originaux (si présents), pause, métadonnées et champs d'observation du fabricant et modèle. La source CNC AV-CNC-01 est une candidate industrielle, CC BY 3.0, contrôlée techniquement par `scripts/acquire_rcs_av.py` ; aucun logo ni bruit de machine n'est certifié par la seule présence des deux pistes. Revue intégrale humaine avant toute republication. Aucune inférence ni données patient.

## Connexion locale simplifiée — correction du portail

Arrêter l'ancienne instance (Ctrl+C dans le terminal qui l'exécute), récupérer la branche actualisée ou extraire le nouveau paquet, lancer `Lancer_RoboCare.cmd`, puis ouvrir http://127.0.0.1:8765/ dans un navigateur externe. Le lanceur active explicitement le mode académique local avec **admin / RoboCareDemo2026!**. Ce mot de passe est public et n'est valable que pour une démonstration isolée ; il ne doit jamais être utilisé pour une instance distante. Les neuf comptes préconfigurés ont des identifiants correspondant aux métiers (admin, responsable, technicien, medecin, manipulateur, sage-femme, finance, achats, fournisseur). Le serveur vérifie les mots de passe via PBKDF2-SHA256 avec sel, délivre une session expirante et applique les rôles. Un nouvel utilisateur choisit son identifiant et mot de passe de démonstration après invitation à usage unique du rôle autorisé par l'administrateur. Comptes et sessions en mémoire ; jetons techniques conservés pour la compatibilité des tests. Aucune identité réelle, aucun IAM de production.

Références audiovisuelles biomédicales : IRM GE Signa Excite HDxt (https://www.medicalimagingsource.com/mri-sounds-inside-scan-room-with-audio-analyzer), vidéos officielles pompes B. Braun Space (https://www.bbraun.co.uk/en/products-and-solutions/therapies/infusion-therapy/Infusion-pumps/b--braun-space-videos.html). Liens documentaires uniquement ; pas de copie, ingestion, validation de licence ou certification du son revendiquée. Le CNC reste un test de lecteur, non un équipement de santé.

## Bibliothèque audiovisuelle intégrée et écoute améliorée — 06/12/2026

Le module multimodal offre trois lecteurs intégrés : IRM en salle d'examen (MRIPETCTSOURCE), Infusomat Space (B. Braun Colombia), portique CT (Commons CC BY-SA 3.0, sans audio). Lecture à la demande dans l'interface, pas une redirection vers le site source ; les deux premiers sont des intégrations officielles YouTube en mode confidentialité renforcée, le troisième un lecteur natif connecté à Commons. Internet et disponibilité chez l'hébergeur nécessaires. Aucun téléchargement YouTube ni inférence scientifique. Les liens source documentent l'attribution. Le bruit exclusif et modèle exact de chaque séquence restent à valider. Aucun transfert des fichiers locaux.

Les deux extraits MIMII conservent leurs données originales, SHA-256, RMS et crêtes. Le lecteur génère une copie d'écoute ×20 (+26,0 dB), initialement à 60 % du volume, sélection originale possible. Aucun changement de modèle, seuil, mesure ou corpus scientifique. Le prototype garde sa charte et sa connexion.


## Préproduction privée — proposition testée hors réseau (06/12/2026)

Le MVP local reste accessible via `Lancer_RoboCare.cmd`, identifiants de démonstration réservés au loopback. La nouvelle configuration [deploy/private-preview](deploy/private-preview/README.md) prépare un test distant sur un hôte autorisé : comptes privés générés, backend loopback, edge TLS restreint et contrôles de frontière. [Recette de préparation](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47610662018) réussie. Aucun serveur distant n'est déployé ; ne pas utiliser les identifiants publics sur Internet. Approbation RCS-91, accès hébergeur et budget restent nécessaires. Le prototype public v7 et sa connexion restent inchangés.


## Incrément local — lecture et démarrage robustes (06/12/2026)

Les vidéos natives vérifiées sont servies avec des plages HTTP simples (206, 416) pour permettre la navigation temporelle ; la vérification SHA-256 précède chaque réponse. Le lanceur Windows fonctionne sans Internet par défaut, AI4I est facultatif (`Lancer_RoboCare.cmd --download-ai4i`), et le panneau indique ND si la source épinglée est absente. La copie d’écoute MIMII ×20 à 60 % conserve les WAV scientifiques originaux ; aucune mesure clinique. Les deux vidéos externes restent dépendantes de leur hébergeur.

