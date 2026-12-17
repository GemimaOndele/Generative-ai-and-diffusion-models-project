# RCS-91 — Inventaire IA Azure et choix du modèle

**Relevé documentaire : 17/12/2026 — auteur technique : Elias**  
**Périmètre :** environnement Azure Container Apps académique, sans qualification clinique. Ce document distingue le modèle présent dans le code, le modèle réellement activé et la cible recommandée.

## 1. Réponse factuelle : qu'est-ce qui tourne actuellement sur Azure ?

**Aucun modèle de langage n'est actuellement attesté comme hébergé et exécuté sur Azure.**

L'environnement Azure documenté contient l'application RoboCare Sentinel dans Azure Container Apps (France Central), avec une image immuable :

- Application : `robocare-sentinel`
- Image source : commit `bb38a2722b117933f4f01ed601b9ed7f901f8b8f`
- Digest ACR : `sha256:9dbf15b8b9a2bd058da04f3753c22967e631d8d8d239394bd6c6f16266e27042`
- État documenté : révision Healthy/Provisioned, ingress HTTPS, trafic 100 %, `GET /healthz` = HTTP 200 `alive`
- Capacité initiale documentée : 1 vCPU / 2 GiB, min replicas 0, max replicas 1
- GPU : aucun GPU alloué ; quota A100 documenté à 0
- Modèle IA : assistant CPU explicitement indiqué comme désactivé pour l'isolation initiale (`RCS_HOSTED_CHAT=off`)

La réponse `/healthz` démontre que le processus web répond. Elle ne démontre ni le chargement d'un modèle, ni une génération LLM. La recette applicative 9/9 documentée est une recette d'authentification/navigation/préférences/notifications ; ce n'est pas un test d'inférence.

**Conclusion à présenter :** Azure héberge actuellement le runtime applicatif et son endpoint HTTPS ; aucun endpoint Azure OpenAI / Azure AI Foundry ni aucune inférence LLM Azure ne sont attestés dans l'inventaire opérationnel disponible. Les modèles ci-dessous sont présents dans le code du projet, mais ne doivent pas être présentés comme actifs sur Azure.

## 2. Modèles identifiés dans le code

Les références suivantes proviennent de `src/rcs/hosted_assistant.py`. Elles sont épinglées par révision, taille et SHA-256 ; elles ne constituent pas une preuve d'exécution sur Azure.

| Rôle dans le code | Modèle / artefact | Version épinglée | Taille | Empreinte SHA-256 | Licence déclarée |
|---|---|---|---:|---|---|
| Principal CPU | LiquidAI LFM2-350M GGUF, Q4_0 | dépôt HF `8fdc9d526b7ed346b19257551b05816c7912ecc2` | 219 306 944 octets | `8e3ebc1c608dc8683adf8c3b3e6a40e2f4eab22aa33b908bff2ac03a1c16d796` | LFM Open License 1.0 |
| Secondaire facultatif | Unsloth SmolLM2-135M-Instruct GGUF, Q4_K_M | dépôt HF `9e6855bc4be717fca1ef21360a1db4b29d5c559a` | 105 454 144 octets | `ed5fa30c487b282ec156c29062f1222e5c20875a944ac98289dbd242e947f747` | Apache-2.0 |
| Runtime | llama.cpp Linux x64 | release `b13043` | 23 819 006 octets | `97afa2b9ca26cbec258f5dccd9f1dc05a0d3ec2b498fef13df67a8ab12a16831` | Licence du projet llama.cpp à conserver avec l'artefact |

### Fonctionnalités et limites

- **LFM2-350M** est le modèle principal du chatbot intégré au code. Il est lancé par llama.cpp sur CPU, lié à `127.0.0.1`, avec une génération à la fois. Il est plus cohérent avec le chemin déjà testé dans le projet et son format Q4_0 pèse environ 219 MB. Il ne faut pas le qualifier de modèle médical ou de système de diagnostic.
- **SmolLM2-135M-Instruct** est un modèle secondaire facultatif. Le routage existant ne l'utilise que pour quelques formulations d'introduction/navigation en anglais lorsque `RCS_HOSTED_SECONDARY=yes`. Il n'est pas un second modèle généraliste de production et sa petite taille ne garantit pas une qualité conversationnelle suffisante en français.
- Le code ne lance pas deux modèles simultanément : il bascule le runtime entre les modèles. Pour une première activation Azure, ne pas activer le modèle secondaire.

### Licence

- La fiche Hugging Face de LFM2-350M indique `lfm1.0`. La licence LFM Open License 1.0 est fondée sur Apache 2.0 mais ajoute une condition sur l'usage commercial des entités dépassant 10 M USD de chiffre d'affaires annuel et des obligations de conservation des notices/attributions en cas de redistribution. L'usage recherche/éducation non commercial est prévu par le texte. Il faut conserver la licence avec le modèle et faire confirmer l'adéquation au statut réel de l'exploitant SaaS avant toute commercialisation.
- La fiche du GGUF SmolLM2-135M indique Apache-2.0. Conserver la licence et les notices de l'artefact.

## 3. Choix technique recommandé pour Azure

**Choix de première étape : LFM2-350M Q4_0, seul modèle, en CPU local au conteneur Azure Container Apps existant — mais désactivé tant que les portes de validation ne sont pas levées.**

Motifs :
1. c'est le modèle principal déjà intégré et épinglé dans le dépôt ; le choisir évite une migration de dernière minute ;
2. le poids quantifié de 219 MB est plus adapté au profil documenté 1 vCPU / 2 GiB qu'un modèle multi-milliards ;
3. l'inférence reste dans le conteneur, sans endpoint fournisseur externe ni clé API payante ;
4. le processus peut rester privé sur loopback ; seul le gateway applicatif authentifié doit être accessible en HTTPS ;
5. le scale-to-zero/minimum replicas 0 limite le temps d'exécution facturé, sans rendre le compute Azure gratuit.

**Réserve importante :** ce choix est un candidat d'intégration et non une validation de qualité. Avant activation, vérifier le démarrage et une génération réelle sur l'image Azure, la mémoire maximale, le temps de réponse, les erreurs, le comportement à froid et les conditions de licence. Ne pas annoncer une capacité de production ou un SLA sur la base de la seule taille du fichier.

**Ne pas activer maintenant :**
- SmolLM2 secondaire : inutile pour la première recette, anglais ciblé et capacité limitée ;
- GPU/A100 : quota A100 documenté à 0 et les profils GPU ACA documentés ne sont pas disponibles en France Central ; aucune migration de région ou dépense n'est recommandée pour la soutenance ;
- Azure OpenAI / Azure AI Foundry : aucun déploiement, modèle, endpoint, quota, coût ou secret de fournisseur n'est attesté ; ne pas créer d'appel payant.

### Option de réévaluation après la soutenance

Si la qualité en français ou le respect des consignes est insuffisant, comparer ultérieurement **Qwen2.5-0.5B-Instruct GGUF Q4** comme candidat alternatif : 0,49B paramètres, Apache-2.0, prise en charge multilingue incluant le français et capacités d'instruction/JSON annoncées par l'éditeur. Ce modèle n'est pas intégré ni testé dans RoboCare Sentinel ; il ne doit donc pas remplacer LFM2 dans la démonstration actuelle sans une PR, un gel de révision/digest et un benchmark comparatif sur le corpus TP04 approuvé.

### 3.1 Choix du modèle pour les essais RCS-92 locaux (à ne pas confondre avec Azure)

La preuve CI isolée référencée dans la branche `dev/platform-monitoring` (`evidence/rcs92/50036240117/smoke.json`, run `50036240117`) a exercé une génération CPU HTTP par modèle, en loopback CI uniquement :

| Rôle recommandé | Modèle | Révision | SHA-256 poids | Licence | Résultat observé |
|---|---|---|---|---|---|
| A — candidat principal | `Qwen/Qwen2.5-0.5B-Instruct` | `eaa56b503cc0a8a4d15de1dd8bd2a7e95a716be2` | `fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe` | Apache-2.0 | 1 génération, 6 278,6 ms, exact match fixture = true |
| B — comparateur léger | `HuggingFaceTB/SmolLM2-135M-Instruct` | `12fd25f77366fa6b3b4b768ec3050bf629380bac` | `5af571cbf074e6d21a03528d2330792e532ca608f24ac70a143f6b369968ab8c` | Apache-2.0 | 1 génération, 3 992,117 ms, exact match fixture = false |

**Choix Elias pour le prochain essai contrôlé : Qwen en A, SmolLM2 en B.** Qwen est préférable pour le parcours francophone et l'instruction/JSON ; la fiche éditeur documente le support de plus de 29 langues dont le français et la licence Apache-2.0. Le résultat exact-match CI est un signal initial, pas une preuve de supériorité statistique : une seule génération par modèle, workload non gelé, aucun test clinique ni de charge. SmolLM2 reste utile comme baseline légère, mais son résultat de fixture n'a pas correspondu.

Ces deux essais sont **CPU loopback CI** et ne démontrent ni un modèle actif sur Azure, ni un smoke Ollama sur le Mac candidat, ni une génération dans le conteneur Azure. Les empreintes Ollama réellement téléchargées sur l'hôte local restent à relever avant le smoke live.

Pour le futur chemin d'inférence Azure, Qwen2.5-0.5B-Instruct est le candidat privilégié à évaluer en raison de son support français et de son Apache-2.0, mais son intégration dans l'image Azure actuelle (runtime Python/llama.cpp) n'est pas faite. Ne pas remplacer le chemin LFM2 existant ni activer Qwen en production sans une PR d'intégration, un digest GGUF distinct, une vérification de mémoire/latence sur 1 vCPU / 2 GiB et une preuve de génération Azure. Le modèle LFM2 reste uniquement le candidat de moindre changement du code d'assistant existant ; sa licence LFM1.0 doit être conservée et vérifiée.

## 4. Localisation d'exécution et preuves

| Élément | Emplacement / état | Preuve disponible | Limite |
|---|---|---|---|
| Application web | Azure Container Apps, France Central | Image/digest, révision Healthy, HTTPS `/healthz` HTTP 200 consignés dans `deploy/azure/README.md` | Prouve le runtime web, pas l'IA |
| LFM2-350M | Dans le code `src/rcs/hosted_assistant.py`; exécution Azure désactivée | URL de poids épinglée, taille et SHA-256 dans le code | Aucun chargement ni génération sur Azure attesté |
| SmolLM2-135M | Code secondaire facultatif ; non activé | URL, révision, taille et SHA-256 dans le code | Pas de preuve d'activation Azure |
| GPU | Aucun | Quota A100 documenté à 0 | Pas de calcul GPU |
| Azure OpenAI / Foundry | Aucun déploiement attesté | Aucun endpoint/modèle/configuration référencé dans l'inventaire | Ne pas déclarer de modèle managé Azure |

Pour établir une preuve d'inférence Azure ultérieure, joindre au minimum : commit source, digest d'image, révision Container Apps, nom/version/digest du modèle, statut de readiness, résultat d'une génération sur fixture synthétique approuvée, latence, pic mémoire, nombre d'appels et preuve qu'aucun prompt/réponse/secret n'a été journalisé. L'artefact de preuve doit exclure prompts, réponses et données personnelles.

## 5. Avis technique Elias sur RCS-91

**Avis technique : GO conditionnel pour la topologie applicative Azure CPU existante ; NO-GO pour l'activation d'inférence live à ce stade.**

Je considère acceptable comme cible de démonstration contrôlée :
- Azure Container Apps en France Central pour le gateway applicatif ;
- modèle CPU local au conteneur, sans endpoint d'inférence public ;
- identité managée et secrets Container Apps, ingress HTTPS, accès applicatif authentifié ;
- Render + Neon conservés comme repli indépendant ;
- aucune ressource GPU ni API fournisseur payante ajoutée.

Les conditions suivantes restent bloquantes avant le GO live :
1. ratification collective RCS-91 et accord explicite du propriétaire de l'environnement sur le périmètre, la région et les coûts ;
2. confirmation de la licence LFM1.0 pour l'usage prévu et conservation des notices ;
3. confirmation des secrets/configuration réellement déployés et de la valeur effective de `RCS_HOSTED_CHAT` sur l'application Azure ;
4. test de démarrage et génération réelle sur Azure, d'abord avec fixture synthétique approuvée ;
5. seuils et protocole RCS-93 fixés avant charge ; procédure de panne/reprise RCS-94 autorisée et réversible ;
6. monitoring minimisé, budget/alertes de consommation et rollback vérifiés.

Ce document constitue mon avis technique et les éléments de preuve disponibles ; il **ne remplace pas le vote des responsables**, n'autorise pas une dépense et ne déclenche pas automatiquement RCS-92/93/94. Les essais live ne doivent commencer qu'après les autorisations et conditions ci-dessus. Tant que les points bloquants ne sont pas confirmés, le repli C (tests hors ligne/contractuels) reste le statut sûr.

## 6. Références de source

- Code du modèle et empreintes : `src/rcs/hosted_assistant.py`.
- Environnement Azure, image, digest, région, capacité et statut initial du modèle : `deploy/azure/README.md`.
- Décision de topologie et portes RCS-91 à RCS-95 : `docs/deployment_decision.md` et `docs/rcs95_tp08_go_no_go.md`.
- Modèle LFM2-350M GGUF : https://huggingface.co/LiquidAI/LFM2-350M-GGUF
- Licence LFM Open License : https://www.liquid.ai/lfm-license
- Modèle SmolLM2-135M GGUF : https://huggingface.co/unsloth/SmolLM2-135M-Instruct-GGUF
- Candidat futur Qwen2.5-0.5B-Instruct GGUF : https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF
- Documentation Azure Container Apps workload profiles : https://learn.microsoft.com/azure/container-apps/workload-profiles-overview
