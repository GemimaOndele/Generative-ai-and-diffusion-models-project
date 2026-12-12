# RoboCare Sentinel — Décision de déploiement TP08 (RCS-91 / RCS-95)

**État du 05/12/2026 : parcours C constaté pour les tests actuels ; NO-GO technique pour l'inférence. Parcours A recommandé sous conditions, non activé.** Version de travail de coordination pour revue d'Ayoub, Omar, Aminata et Elias. Aucun budget ni accès à des données réelles n'est engagé.

## 1. Comparatif des architectures

| Critère | A — CPU local | B — GPU distant | C — sans moteur |
|---|---|---|---|
| Topologie | Compose, moteur Ollama, API sur loopback ; réseau privé | VM NVIDIA autorisée, vLLM, tunnel SSH, pas de port IA public | API désactivée, tests logiciels, preuve de blocage |
| Données | Uniquement fixture documentaire synthétique autorisée ; prompts locaux | Transfert à interdire avant droits, région, rétention, budget, sécurité validés | Aucune génération ni transfert |
| Coût | Électricité / matériel / temps à documenter, non gratuit par hypothèse | GPU-heure, stockage, réseau, exploitation, arrêt et facture | Aucun coût d'inférence mesuré ; temps/CI restent à distinguer |
| Risques | RAM/latence, modèle non téléchargé, isolement, disponibilité | Coûts, exposition, transfert, disponibilité et licences | Impossible de démontrer l'inférence ou la qualité métier |
| Décision | Candidat prioritaire | Option non autorisée à ce stade | État technique constaté, NO-GO inférence |

## 2. Topologie observée et cible

```mermaid
flowchart LR
  subgraph Actual["AS BUILT — PR #55, tests"]
    S["Smoke local, fixture fixe"] --> H["API loopback HTTP standard-library"]
    H --> Z["health 200"]
    H --> R["readiness 503 / inférence désactivée"]
    R --> N["NO-GO technique"]
  end
  subgraph Candidate["TO BE — parcours A à valider"]
    U["Poste de démonstration"] --> A["API 127.0.0.1"]
    A --> P["Politique source / modèle / budget"]
    P --> O["Moteur Ollama isolé"]
    P --> T["Traces minimisées"]
  end
```

Le service #55 est actuellement Python standard-library, pas FastAPI ni Docker Compose déployé. L'adaptateur attend une origine loopback exacte : le réseau Compose privé nécessite une adaptation explicite et testée du transport (ou moteur local sur l'hôte avec port publié uniquement sur loopback), pas une désactivation du garde-fou. Ne pas configurer un nom distant ou exposer 11434/8000 à Internet. Le MVP #53 sur 8765 est un autre processus : il ne prouve pas l'inférence TP08.

## 3. Préconditions d'activation A

- Choisir une machine autorisée et consigner CPU/RAM, système, moteur/version, modèle exact/tag et empreinte vérifiée, licence des poids et conditions de redistribution, source synthétique et droit d'utilisation. Aucun modèle n'est imposé par ce document.
- Architecture et frontière validées par Ayoub ; sécurité/usage par Aminata ; version du modèle et configuration par Elias ; capacité/coût par Omar. Les drapeaux `TP08_ENABLE_INFERENCE=1` et `TP08_DATA_AUTHORIZED=1` ne sont activés qu'après validation requise.
- API loopback, aucune entrée libre dans l'incrément initial, 64 tokens maximum, absence de proxy/redirection, aucune conservation de prompts ou réponses dans la preuve. Pas de secret dans Git ; variables locales ; logs minimisés ; arrêt du service en fin d'essai.
- Mises à jour et rollback : versions épinglées, documenter SHA et modèle, conserver POC SQLite V1, tester rétablissement uniquement sur propre service ; si readiness échoue, attente/refus et aucune preuve PASS.
- Le passage à Compose/FastAPI est une intégration à réaliser selon topologie réelle, non une capacité présente. Aucun SLA de production ni accès hospitalier.

## 4. Preuve actuelle : parcours C

PR #55, code testé sur `409baf9dc6043c4f3cd547457816fd6d2d082021` : [run 47529764416](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47529764416), 12 tests réussis, dont HTTP réel sur loopback, health 200, readiness 503, inférence non tentée et décision NO_GO_TECHNIQUE. Le smoke est généré dans un dossier temporaire du test, pas une preuve de modèle disponible. Tests de sécurité du contrat : URL exacte, no proxy/redirect, Host/Origin, refus de saisie libre. Aucun résultat de qualité métier ou mesure de coût/énergie.

## 5. Critères d'acceptation et séquence TP08

RCS-91 : document et comparaison prêts ; choix et frontière à relire/ratifier. RCS-92 : seulement après accord, exécuter health/readiness et réelle inférence, exporter evidence/smoke.json sans prompt/réponse, SHA et contexte matériel. RCS-93 : charge sur la même fixture et le même modèle, concurrence 1 puis 3 à ajuster avant essai, 64 tokens, 12 puis 18 requêtes proposées (démarrer à 4 si CPU faible), N, erreurs, moyenne, p95 indicatif et débit ; succès HTTP distinct du succès métier. RCS-94 : arrêter le propre backend, démontrer 503 puis reprise avec trace d'une nouvelle inférence, durée et risques. RCS-95 : matrice fonctionnel, sécurité, capacité, fiabilité, économie ; NO-GO sans inférence ou sécurité non maîtrisée, aucun GO clinique. SLO à fixer avant mesure.

## 6. Économie et décision

Comparaison pédagogique 150 EUR API / 120 EUR GPU = 30 EUR d'écart arithmétique, non une facture ni une comparaison validée. Coût par succès métier = coût alloué au même workload / succès métier validés, ND si coût incomplet ou zéro succès. Énergie et CO2e ND sans mesure/estimation sourcée. Réutiliser les registres RCS-90. Voir docs/50_rcs95_tp08_decision_preparation.md et docs/59_rcs43_architecture_as_built_target.md. Le choix de préparation C n'autorise aucune dépense, ni inférence réelle, ni transfert de données.

## Hébergement multimodal cible

Voir docs/60_rcs43_multimodal_storage_hosting.md : Pages public statique + MVP local privé en premier ; front Vercel éventuellement, API et PostgreSQL/objet privés en cloud seulement après benchmark, droits, sécurité, budget et approbation. Pas de publication de données réelles ni connexion automatique à localhost. Candidats non déployés.


## Actualisation des preuves et décision de coordination — 05/12/2026

Le [prototype public](https://gemimaondele.github.io/Generative-ai-and-diffusion-models-project/platform/) est vérifié sur HTTPS ([run 47569701443](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47569701443)). Le [MVP local #53](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/53) possède une recette exécutée sur c9c0355 (28/28 workflows ; [run 47569271760](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47569271760)). Démarrage : `python scripts/run_rcs_mvp.py --download-ai4i`, puis http://127.0.0.1:8765. Le serveur local n'est pas à publier sur Internet.

Le dossier RCS-95, section 7 de docs/50_rcs95_tp08_decision_preparation.md, consolide les preuves actuelles. La préparation de coordination est achevée pour le parcours C ; le GO d'inférence reste refusé faute de preuve et validation collective RCS-91. Les trois scénarios financiers de sensibilité RCS-90 sont des hypothèses non ratifiées, isolées des registres réels. Aucun changement de responsabilité ni ratification implicite.


## 06/12/2026 — Préproduction privée du MVP, distincte de l'inférence

Une proposition de frontière de test a été implémentée dans `deploy/private-preview/` et `src/rcs/preview_gateway.py`. Elle ne change pas la décision TP08 : parcours C, NO-GO inférence. Prototype GitHub Pages v7 publié, MVP local fonctionnel ; URL distante non provisionnée. Le serveur WSGI continue d'écouter sur 127.0.0.1:8765. Le reverse proxy TLS envisagé, sur le même hôte, doit écraser le secret d'edge et contrôler un réseau de test étroit ; aucune exposition du port backend. Comptes de test privés distincts et générés hors Git, aucun jeton d'amorçage accepté, sessions révoquées, pas d'identité institutionnelle. L'environnement refuse le démarrage sans activation explicite après ratification.

Preuve [47610662018](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47610662018) : trois tests de frontière, échec attendu sans approbation, image Docker construite et démarrage de préparation hors réseau. Ce n'est pas une preuve de TLS public, de charge ou de déploiement. Le fichier Caddyfile n'a pas été appliqué à un hôte. Aucun fournisseur choisi, compte cloud connecté, coût engagé ou URL distante créée. Render proposé comme candidat à examiner ; ne pas réutiliser les ressources DSCC. RCS-91 : validation collective et choix de l'hébergeur, budget, DNS, réseau/VPN, TLS, rétention et plan de repli encore nécessaires avant activation. Voir [runbook](../deploy/private-preview/README.md).
