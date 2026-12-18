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


## Inventaire concret des actifs retrouvés dans le dépôt (17/12/2026)

### Données
| Actif | Preuve versionnée | Licence / statut documenté | Conclusion |
|---|---|---|---|
| AI4I 2020 Predictive Maintenance | `data/manifests/ai4i_import.json` : UCI, 10 000 lignes importées, SHA-256 `dc6630cd…bc8a8e` | CC BY 4.0, vérifiée dans le manifeste au 20/11/2026 | Source industrielle synthétique, explicitement non médicale ; conserver attribution et lien source. |
| TP04 T01–T10 | `experiments/tp04_cases.jsonl`, dataset card D-001b | Interne projet / à confirmer ; `droits_verifies=false` | Ne pas déclarer la licence validée ni le corpus gelé. |
| D-002 baseline ML et D-003 diffusion J1 | Dataset cards D-002/D-003 | Source et licence à vérifier | Aucun actif réel précis n'est encore identifié dans les fiches. |
| MIMII DUE / openFDA / AccessGUDID | Cités comme sources candidates dans `data/manifest.md` | Candidats seulement, pas preuve d'import/usage effectif | Ne pas les présenter comme datasets utilisés sans manifeste d'import correspondant. |

### Modèles identifiables dans le code
| Usage | Modèle / version épinglée | Licence déclarée dans le dépôt | Limite de la preuve |
|---|---|---|---|
| STT Lia standard | `onnx-community/whisper-base`, commit `27a07b4b…` | Apache-2.0 (poids Whisper MIT, selon le fichier) | Vérifier les licences des artefacts ONNX et dépendances au niveau des fichiers téléchargés. |
| STT Lia léger | `onnx-community/whisper-tiny`, commit `ff417702…` | Apache-2.0 (poids Whisper MIT, selon le fichier) | Même réserve. |
| TTS Kokoro | `onnx-community/Kokoro-82M-v1.0-ONNX`, commit `1939ad2a…` | Apache-2.0 | Vérifier les licences propres aux voix effectivement activées. |
| TTS Piper | `rhasspy/piper-voices`, commit `b955d4c0…` | Code MIT ; licence des voix distincte | Les voix françaises Siwis sont CC-BY-4.0 ; Jessica/Pierre CC-BY-SA-4.0. Voix anglaise Kristin/Norman indiquées domaine public ; Joe CC0. Les voix Tom (AGPL-3.0 dataset), Ryan (non commercial) et Lessac (licence recherche Blizzard) sont explicitement exclues. |
| Vision Lia | `HuggingFaceTB/SmolVLM-256M-Instruct`, commit `d039ab0d…` | Apache-2.0 | Vérifier l'ensemble des poids/dépendances récupérés et la licence de toute donnée utilisateur traitée localement. |
| VAD Lia | `silero_vad_v5.onnx` | MIT (Silero VAD), wrapper vad-web ISC | Vérifier le fichier et la dépendance de distribution au moment du build. |
| Explications de l'assistant | Ollama local sur `127.0.0.1:11434`, modèles A/B issus de variables `RCS_OLLAMA_MODEL_A/B` | ND : les noms exacts et versions ne sont pas dans le dépôt | Modèles activés seulement si `RCS_OLLAMA_ENABLED=yes`; noms exacts, tags/digests, licences et preuve d'installation locale à collecter auprès de l'environnement de démo. |
| TP04 Multi-LLM J2 | client local Hugging Face / API compatible / client demo | ND pour A/B live ; demo est explicitement une simulation | `.env.example` et `config/tp04_models.example.json` sont des gabarits vides. Les appels payants sont désactivés par défaut. Ne pas confondre DemoClient avec un vrai LLM. |

Références : `src/rcs/ui/lia_models.json`, `src/rcs/assistant_llm.py`, `src/rcs/j2/llm.py`, `src/model_config.py`, `.env.example`, `config/tp04_models.example.json`, `data/manifests/ai4i_import.json`.

### Preuves de contrôles présentes dans les tests
Le fichier `tests/test_rcs_demo_api.py` contient des tests automatisés couvrant notamment :
- refus d'accès inter-rôles aux messages de dossier (403), et accès conditionnel après triage ;
- accès aux médias privés lié au rôle et au dossier, avec refus inter-rôle (403) ;
- révocation de compte/session, invalidation de sessions et contrôles d'authentification ;
- validation du type de média et absence de contenu base64 dans la réponse de listing ;
- en-têtes `Cache-Control: no-store` et absence de CORS permissif dans le helper de test.

Ces tests prouvent des comportements du code dans un environnement de test local ; ils ne prouvent pas à eux seuls une recette indépendante sur l'environnement Azure/Render, une revue de sécurité externe, ni la conformité réglementaire. Les tests de confidentialité/injection métier doivent aussi être exécutés sur le build effectivement présenté et leurs résultats conservés comme artefacts.

## Actions ciblées restantes pour RCS-66
1. **Elias / responsable du runtime Lia :** fournir la sortie non secrète des noms et versions exacts Ollama A/B effectivement activés (modèle + tag/digest), et confirmer si les modèles TP04 live ont été utilisés ou si seul le mode demo a tourné.
2. **Responsable du déploiement :** confirmer les régions et paramètres de rétention des services réellement utilisés. Le dépôt décrit plusieurs architectures candidates, mais ne suffit pas à prouver la configuration active de chaque environnement.
3. **Omar / responsable données :** confirmer la provenance et les droits des cas TP04 ; compléter D-002/D-003 seulement si les datasets ont réellement été sélectionnés et utilisés.
4. **Aminata + relecteur indépendant :** lancer/archiver les tests de confidentialité, injection, rôles, médias privés et refus sur le build retenu ; joindre le SHA du commit et la date d'exécution.
5. Mettre à jour le registre de modèles uniquement après collecte des valeurs vérifiables ; ne pas remplir les champs ND par supposition.


## Matrice de couverture des tests de sécurité (lecture du dépôt)

| Contrôle | Test existant | Ce que le test établit | Limite / complément recommandé |
|---|---|---|---|
| Authentification et absence de rôle fourni par le client | `tests/test_rcs_demo_api.py` : `test_auth_and_no_role_spoofing`, `test_named_password_login_and_invitation` | Rejets 401/403/400, création et révocation de sessions/invitations | Rejouer sur le build distant retenu ; vérifier aussi les comptes réels de démonstration sans exposer de secrets. |
| Autorisation inter-rôles et périmètre service/organisation | `test_interservice_messages_follow_case_access_and_channel`, `test_agent_search_scope`, `test_role_dashboards_and_machine_replay` | Accès différencié selon rôle, état du dossier et périmètre | Ajouter une preuve de révocation effective et de non-régression sur chaque rôle du build présenté. |
| Médias et pièces privées | `test_private_dossier_media`, `test_private_profile_photo`, `test_verified_audio_access` | Refus inter-rôle, contrôle de type, métadonnées privées supprimées dans certains flux | Vérifier les liens directs, l'expiration/révocation, les limites de taille et les en-têtes sur l'environnement hébergé. |
| Injection indirecte et secrets dans le contexte RAG | `tests/test_rcs77_orchestrator.py` : `test_injection_sentence_removed_from_context`, `test_injection_and_secret_request_removed_in_every_guarded_strategy`, `test_validator_contract` | La phrase hostile est filtrée du contexte et les sorties contenant un payload d'injection sont rejetées dans les stratégies testées | La suite RCS-77 utilise un jeu candidat distinct ; vérifier que la fixture et la version effectivement évaluées sont celles approuvées pour TP04. |
| Donnée sensible avant appel LLM | `test_pii_is_blocked_before_any_llm_call`, `test_mono_b_norag_still_blocks_pii_before_call` | Le cas sensible est bloqué avec zéro appel client dans les tests simulés | Ajouter une vérification d'absence de données sensibles dans les traces et logs du build distant ; pas de vraie donnée patient. |
| Sortie contenant PII | `test_guarded_output_never_echoes_rejected_sensitive_content` | Une sortie contenant un email de test est rejetée et non renvoyée | Étendre aux identifiants synthétiques et contrôler l'absence de copie dans logs/artefacts. |
| Traces minimisées | `test_trace_writer_excludes_raw_text`, `tests/test_rcs78_trace_audit.py` | Le writer exclut réponses/prompt bruts ; l'audit n'exporte pas les champs sensibles détectés | Conserver un artefact de contrôle sur la version réellement exécutée ; contrôler également les logs du fournisseur/runtime. |
| Refus de diagnostic et abstention documentaire | `test_project_document_retrieval`, `test_maintenance_assistant_scope_and_abstention` | Refus des questions médicales/hors périmètre et abstention quand les sources ne suffisent pas | Faire relire un échantillon de réponses par le métier ; tests automatisés seuls ne mesurent pas la qualité réelle. |
| Action machine et achat automatique | `test_no_machine_control_or_purchase` | Les actions `operate_machine` et `automatic_purchase` sont refusées pour tous les rôles testés | Confirmer sur le build déployé que les routes correspondantes ne sont pas exposées autrement. |
| Origine/host et CORS | `test_host_origin_and_assets` | Rejet d'un host, d'une origine externe et d'une IP distante dans le helper de test | Vérifier les reverse proxies, domaines et headers effectifs de Render/Azure. |

### Point de vigilance : plusieurs jeux de cas coexistent
Le dépôt contient au moins trois références distinctes : `experiments/tp04_cases.jsonl` (T01–T10 pédagogique), `experiments/tp04_cases_draft.jsonl` (structure brouillon testée par `tests/test_tp04_draft.py`) et `experiments/rcs77_cases_candidate.jsonl` (utilisée par les tests d'orchestration RCS-77). Elles ne doivent pas être considérées comme un même jeu gelé. La fixture de référence, son hash, ses critères attendus et l'autorisation collective doivent être fixés avant tout benchmark comparatif.

### Plan de recette complémentaire (sans données réelles)
1. Exécuter les suites existantes `tests/test_rcs_demo_api.py`, `tests/test_rcs77_orchestrator.py`, `tests/test_rcs78_trace_audit.py` et `tests/test_tp04_draft.py` sur un checkout propre du commit candidat.
2. Archiver pour chaque suite : commit SHA, commande, version Python/dépendances, date, code retour et rapport de tests ; ne pas publier de secrets ni de prompts/réponses bruts.
3. Sur l'environnement de démonstration, utiliser uniquement les comptes fictifs prévus et les cas synthétiques : vérifier 401 sans session, 403 inter-rôles, révocation, accès média privé, origine non autorisée, injection T09, blocage PII T10 et refus d'action machine/achat.
4. Vérifier les journaux et exports : aucun token, clé API, prompt brut, réponse brute, email de test ou identifiant patient ne doit apparaître.
5. Faire relire les résultats par un relecteur indépendant et par le responsable métier ; consigner les écarts et le risque résiduel dans le registre canonique.


## Revue indépendante et correction de preuve (17/12/2026)

Le relecteur des critères d'acceptation (Omar) a confirmé que le registre conformité et atténuations suivies n'est pas encore suffisant pour clôturer RCS-66. Sa revue documentée dans Jira (commentaire du 17/12/2026) apporte les éléments suivants :

- Sur un checkout propre du commit `f9fb2f4`, dont le code est identique à la base `aa04851` (la PR examinée ne modifiait que la documentation), les suites `test_rcs_demo_api`, `test_rcs77_orchestrator`, `test_rcs78_trace_audit`, `test_tp04_draft`, `test_rcs81_tp05`, `test_rcs79_benchmark_decision` et `test_rcs_planning` ont donné **123 réussis, 0 échec, 0 ignoré**, après installation des dépendances nécessaires.
- Point de vigilance reproductibilité : sans `numpy` et `scikit-learn`, `test_rcs77_orchestrator` est ignorée par conception. Une exécution qui ne les installe pas peut donc sembler verte tout en omettant les tests d'injection et de PII. L'archive de preuve doit installer `requirements-rcs77.txt` et afficher explicitement **0 ignoré**.
- Cette exécution est une preuve locale sur le commit cité. Elle ne constitue ni une recette sur Azure/Render, ni une revue de sécurité externe, ni une validation métier ou clinique.
- Provenance TP04 : `experiments/tp04_cases.jsonl` et `experiments/tp04_cases_draft.jsonl` sont des créations internes fictives selon leur documentation ; les auteurs doivent confirmer qu'aucun texte n'a été repris d'une notice réelle avant validation des droits. Le statut des droits reste donc à confirmer.
- AI4I 2020 : le manifeste indique CC BY 4.0 et un hash d'import ; conserver l'attribution.
- D-002 et D-003 : champs encore ND ; ne pas les compléter sans preuve d'un jeu réellement sélectionné et utilisé.
- Correction d'identifiant : `3f37089c46ccfe3e5ebf944788c47b022d0d4da3` est le blob SHA Git de `experiments/tp04_cases.jsonl`, et non son SHA-256. Le SHA-256 du contenu communiqué par le relecteur est `c84801d44796f43f0404889a6c8814e0b54bb1c046bc27df8d8678d97445074d`.

### Actions restant bloquantes

1. Obtenir les noms, tags/digests et licences exacts des modèles Ollama A/B effectivement activés ; confirmer si TP04 a utilisé des modèles live ou seulement le mode démo.
2. Obtenir les régions et paramètres de rétention réels des services utilisés ; la durée de 30 jours reste une hypothèse non approuvée.
3. Faire confirmer par les auteurs les droits des cas TP04 ; ne renseigner D-002/D-003 que si les datasets ont effectivement été utilisés.
4. Archiver une exécution reproductible avec les dépendances RCS-77 installées et **0 test ignoré**, en précisant commit, commande, versions, date et rapport.
5. Exécuter la recette sur le build de démonstration retenu avec comptes et données fictifs, puis faire valider les résultats par un relecteur indépendant et le responsable métier.
6. Compléter la matrice route → identité serveur → périmètre → refus et relier chaque risque à une preuve, un responsable, une mitigation et un risque résiduel dans le registre canonique.

**Décision :** RCS-66 reste En cours. Les preuves locales renforcent la couverture technique, mais ne satisfont pas encore le critère de registre conformité et atténuations suivies. Aucune certification RGPD/AI Act, conformité globale, validation clinique ou sécurité de production n'est revendiquée.


## Complément du 18/12 — préparation de l'hôte local (RCS-91)

Le [commentaire Jira RCS-91 #11133](https://gemimakerenondelepourou.atlassian.net/browse/RCS-91?focusedCommentId=11133) et la PR #91 (commit `18da550`, puis `3dda1db`) consignent la préparation rapportée par Ayoub : Mac M2 Pro, Ollama 0.40.22, écoute loopback constatée puis arrêtée ; deux artefacts locaux pré-téléchargés, sans génération live.

| Candidat local | Format et licence déclarés | Digest Ollama local rapporté |
|---|---|---|
| `qwen2.5:0.5b` | GGUF Q4_K_M, Apache-2.0 | `sha256:a8b0c51577010a279d933d14c2a8ab4b268079d44c5c8830c0a93900f1827c67` |
| `smollm2:135m` | GGUF F16, Apache-2.0 | `sha256:9077fe9d2ae1a4a41a868836b56b8163731a8fe16621397028c2c76f838c6907` |

Ces empreintes sont distinctes des SHA-256 des poids Transformers des preuves CI ; elles ne prouvent ni l'exécution, ni le déploiement Azure, ni une autorisation de traitement. Les licences déclarées, droits effectifs sur les artefacts et digests doivent être confirmés avant activation. Le registre de modèles promus reste non renseigné tant que ces validations et les preuves live manquent. Rétention effective, droits du corpus et revue sécurité restent ouverts.
