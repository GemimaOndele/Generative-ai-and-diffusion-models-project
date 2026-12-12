# 95 — Lia sur l'appareil : voix naturelle, interruption et compréhension d'images

| Champ | Valeur |
|---|---|
| Lot | Lia, refonte (cahier de mission Omar ; choix du moteur validé le 10/12 : modèles dans le navigateur) |
| Ticket Jira réutilisé | RCS-21 |
| Branche | `feat/omar-rcs-lia-voice-vision` (empilée sur la PR Lia OCR #79) |
| Coût | Aucun service payant. Hugging Face ne sert que les fichiers de modèles publics. |

## 1. Ce qui change pour l'utilisateur

Dans RoboCare AI, réglages « Langue, voix et vitesse » :

- **Moteur vocal** : « Voix du navigateur » (comportement actuel, inchangé) ou **« Lia sur l'appareil (local) »**.
- Au premier choix du moteur local, une confirmation indique le volume à télécharger (environ 140 Mo en profil standard) et rappelle que seuls les fichiers de modèles sont demandés. Les modèles restent ensuite dans le navigateur : aux connexions suivantes, **aucune requête vers Hugging Face** (mesuré, § 4).
- **Voix** naturelles féminines et masculines en français et en anglais, **vitesse** et **expressivité** réglables.
- **Conversation vocale** : détection de fin de parole sur l'appareil (réglage « Naturelle · 0,7 s » ajouté), transcription locale, réponse lue **phrase par phrase dès que la première est prête**.
- **Interruption naturelle** : parler pendant que Lia parle baisse immédiatement sa voix, puis l'arrête si la parole dure plus de 0,35 s ; la phrase de l'utilisateur est transcrite et traitée comme un nouveau tour.
- **Images** : « Décrire l'image (IA locale) » sur les photos jointes ou capturées, « Analyser le document (OCR + IA locale) », « Décrire la vidéo (3 images) », et **« Analyse en direct »** dans le panneau caméra.
- **Effacer les modèles locaux** libère le stockage du navigateur.
- Mesures affichées à chaque tour : fin de parole détectée, durée de transcription, fin de parole → texte, première phrase audible, mémoire de la page, taille du cache.

Le moteur du navigateur reste le **mode de secours** : si l'appareil n'est pas compatible, si l'utilisateur refuse le téléchargement ou si un modèle échoue, l'assistant revient automatiquement à la voix du navigateur avec un message, sans perte de fonction.

## 2. Architecture

| Élément | Fichier | Rôle |
|---|---|---|
| Contrôleur | `src/rcs/ui/lia_local.js` | Capacités de l'appareil, profils, capture micro, lecture progressive, interruption, vision, mesures |
| Moteurs | `src/rcs/ui/lia_worker.js` (worker module) | Whisper (reconnaissance), Piper / Kokoro (voix), SmolVLM (vision) |
| Fin de parole | `src/rcs/ui/lia_vad_worker.js` | Silero VAD v5, worker séparé pour rester réactif pendant la synthèse |
| Capture | `src/rcs/ui/lia_capture_worklet.js` | AudioWorklet à 16 kHz, annulation d'écho, réduction de bruit et gain automatique du navigateur |
| Versions figées | `src/rcs/ui/lia_models.json` | Dépôt, révision Git exacte, type de quantification, licence, taille |
| Runtime | `src/rcs/lia_runtime.py`, `scripts/fetch_lia_runtime.py` | Bibliothèques JS/WASM installées depuis npm à la construction, contrôle SHA-512 du registre et SHA-256 par fichier ; **non versionnées** |

Profils choisis automatiquement :

| Profil | Condition | Reconnaissance | Voix |
|---|---|---|---|
| complet | WebGPU disponible et ≥ 8 Go | Whisper base (WebGPU) | Piper + Kokoro (anglais) |
| standard | sans WebGPU, ≥ 4 Go | Whisper base q8 (WASM) | Piper |
| léger | < 4 Go ou économie de données | Whisper tiny q8 (WASM) | Piper |

Gestion de l'écho : contraintes `echoCancellation`, `noiseSuppression`, `autoGainControl` du micro ; seuil de détection plus strict (probabilité 0,85 pendant 0,25 s) quand Lia parle ; baisse de volume immédiate puis confirmation à 0,35 s ; filtre textuel existant `robocareLikelyEcho` sur la transcription. Si le navigateur n'applique pas l'annulation d'écho, un message conseille un casque.

## 3. Modèles, versions et licences

| Usage | Modèle (révision figée) | Licence |
|---|---|---|
| Reconnaissance | `onnx-community/whisper-base` @ `27a07b4b52b3a4c5886134bb4320e93e1a4bbc7c` ; `whisper-tiny` @ `ff4177021cc41f7db950912b73ea4fdf7d01d8e7` | Apache-2.0 (poids OpenAI Whisper MIT) |
| Voix FR | Piper `fr_FR-siwis-medium` (F), `fr_FR-upmc-medium` Jessica (F) / Pierre (M), `rhasspy/piper-voices` @ `b955d4c0b44d917ff51af8cd5710545f874ccc54` | code MIT ; données CC-BY-4.0 (siwis), CC-BY-SA-4.0 (upmc) |
| Voix EN | Piper `kristin` (F, domaine public), `joe` (M, CC0), `norman` (M, domaine public) ; Kokoro 82M (6 voix, WebGPU) @ `1939ad2a8e416c0acfeecc08a694d14ef25f2231` | Apache-2.0 (Kokoro) |
| Vision | `HuggingFaceTB/SmolVLM-256M-Instruct` @ `d039ab0d4b9311b617e8ffec1d06c8464364aeb3` | Apache-2.0 |
| Fin de parole | Silero VAD v5 (via `@ricky0123/vad-web` 0.0.31) | MIT / ISC |

Exclues volontairement : `fr_FR-tom` (jeu de données AGPL), `en_US-ryan`/`hfc` (non commercial), `en_US-lessac` (licence de recherche Blizzard). Les empreintes SHA-256 des voix Piper sont vérifiées dans le navigateur avant usage.

Runtime (npm, versions exactes) : `@huggingface/transformers` 4.3.2 (Apache-2.0), `onnxruntime-web` 1.31.0-dev.20260914-8d85527a0 (MIT), `@diffusionstudio/piper-wasm` 1.0.0 (MIT, **embarque eSpeak-NG sous GPL-3.0-or-later** pour la phonétisation, servi tel quel et non modifié hormis une ligne d'export ; à signaler à l'équipe avant une diffusion commerciale), `@ricky0123/vad-web` 0.0.31 (ISC).

## 4. Preuves

Recette `scripts/lia_voice_vision_recipe.py` (application réelle sur boucle locale, Chromium sans écran, conteneur Linux 4 cœurs sans GPU, WASM mono-fil), **mesurée une fois le 10/12/2026**. Rapport complet : `artifacts/lia-voice-vision/report.json` (copie et captures dans les fichiers du projet, `robocare/lia-voice/`).

**Téléchargement et cache**

| Mesure | Résultat | Nature |
|---|---|---|
| Premier chargement, profil standard (Whisper base q8 + voix Siwis) | 134,4 Mo téléchargés en 36 requêtes, prêt en 17,6 s | mesuré (débit du conteneur) |
| Modèle de vision au premier usage | 171,2 Mo | mesuré |
| Démarrage suivant (même navigateur, 3 essais) | **0 requête vers Hugging Face**, prêt en 8,4 à 10,0 s (chargement des modèles en mémoire et préchauffage) | mesuré |
| Contrôle de confidentialité de chaque requête externe | 0 anomalie : GET uniquement, sans corps, sans cookie ni Referer, révision figée | mesuré |
| Erreurs de page / violations CSP | 0 / 0 | mesuré |

**Reconnaissance vocale (Whisper base q8, WASM)**, fichiers audio à transcription connue :

| Échantillon | Transcription | Taux d'erreur mots | Durée |
|---|---|---|---|
| Phrase métier FR, voix Piper « Pierre » (synthétique) | « La pompe à perfusion SIM-004 affiche une alarme de pression basse. Que doit-je vérifier? » | 17,6 % (le nom « Lia » est perdu) | 5,6 s |
| Voix humaine FR (échantillon court, référence documentaire) | exacte | 0 % | 4,8 s |
| Phrase métier EN, voix Piper « Joe » | « Hello, Leah, the Infusion Pump… » | 6,7 % | 4,5 s |
| Voix humaine EN (discours de J. F. Kennedy, domaine public) | exacte hors ponctuation | 0 % | 4,6 s |

**Conversation au micro (micro simulé par Chromium, réglage de fin de tour indiqué)**

| Tour | Fin de tour | Fin de parole → début de la voix de Lia | Taux d'erreur | Interruption de Lia |
|---|---|---|---|---|
| FR synthétique | 0,7 s | 7,3 s | 35 % (« Lia » → « il y a », « affiche » → « à fiche ») | oui, après la 1re phrase |
| EN synthétique | 0,7 s | 6,4 s | 13 % | oui, après 2 phrases |
| EN humain | 2 s | 8,0 s | 9 % | oui |

Décomposition typique : attente de fin de tour (0,7 s), transcription (≈ 5 s), réponse serveur (ici une réponse de test scriptée, 0,02 s, **ce n'est pas un LLM**), synthèse de la première phrase (≈ 1 s, la suite est calculée pendant la lecture).

**Voix (6 voix Piper, première phrase audible)** : FR Siwis 1,39 s, Jessica 1,34 s, Pierre 1,53 s ; EN Kristin 1,80 s, Joe 1,10 s, Norman 1,08 s. Calcul plus rapide que la lecture (≈ 1,3 s de calcul pour ≈ 3 s d'audio).

**Mémoire** : processus Chromium 1,1 Go avant activation, 2,0 Go après chargement de la voix et de la reconnaissance, 2,5 Go avec la vision (RSS Linux, tous processus du navigateur) ; cache des modèles 565 Mo (toutes les voix testées + vision).

**Vision (SmolVLM 256M, WASM)** : photo d'équipement : premier mot après 11,6 s, description en 20,7 s ; étiquette (OCR + vision) 58 s ; vidéo 3 images 43 s. **Qualité insuffisante** (voir limites).

**WebGPU** (adaptateur logiciel SwiftShader, sans vraie carte graphique) : chemin fonctionnel vérifié, `device = webgpu`, transcription EN exacte (0 %), voix Kokoro produite. Durées (6,5 min de chargement) **non représentatives** d'un GPU réel ; à mesurer sur un PC de l'équipe.

**Mode de secours** : runtime absent du serveur → message « Lia sur l'appareil indisponible (moteur local non installé sur ce serveur). Retour à la voix du navigateur » et moteur repassé sur « Voix du navigateur » (capture `09-mode-secours.png`).

**Non-régression** : `pytest` 550 OK, 6 ignorés ; `tests/test_rcs_lia_voice_vision.py` 10 OK ; recettes navigateur plateforme, navigation professionnelle, UX-02, UX-03, Lia OCR : PASS.

## 5. Confidentialité et sécurité

- Le navigateur ne demande à Hugging Face que des fichiers de modèles publics, en `GET`, sans corps, sans cookie ni `Referer` (vérifié requête par requête dans la recette). Hugging Face voit l'adresse IP et le nom des modèles, rien d'autre. Aucun son, image ou texte ne quitte l'appareil.
- Toutes les requêtes sont **forcées sur la révision figée**, y compris les sondes de métadonnées que Transformers.js 4.3.2 émet sur `main` ; le cache est indexé par ces URL figées.
- CSP : seule ouverture ajoutée, `connect-src https://huggingface.co https://*.hf.co`. Pas d'`unsafe-eval`, pas d'`unsafe-inline`. Le runtime est servi par l'application (liste fermée, contrôle SHA-256, `503` si absent ou altéré).
- Aucun poids de modèle ni runtime dans GitHub (`.gitignore`, test dédié).
- Les descriptions d'images et transcriptions ne sont **jamais** envoyées automatiquement au modèle serveur : insertion manuelle après confirmation, marquée « non fiable, à vérifier ».

## 6. Limites (honnêtes)

- **Latence encore loin d'une conversation type Gemini Live** sur CPU : 6 à 8 s entre la fin de parole et la voix de Lia, dont ≈ 5 s de Whisper (il traite toujours une fenêtre de 30 s). Pistes : profil WebGPU sur un vrai GPU (à mesurer), Whisper tiny (≈ 3 s, moins précis), WASM multi-fil (exige l'isolation cross-origin, incompatible avec les vidéos YouTube intégrées : non activé).
- **Vision SmolVLM 256M peu fiable** : descriptions souvent fausses (un dispositif d'arthroscopie décrit comme « un pistolet ») ou inventées. Résultats affichés comme « non fiables, à vérifier », jamais utilisés pour un diagnostic. Prochaine étape proposée : essayer SmolVLM 500M (≈ 2× plus lourd) et le mesurer de la même façon.
- Le modèle de vision répond en anglais ; pas de traduction locale.
- Whisper ne connaît pas le nom « Lia » (« Leah », « il y a ») ; les identifiants « SIM 4 » sont normalisés en `SIM-004`.
- Kokoro (voix anglaises les plus naturelles) seulement avec WebGPU ; en français, voix Piper uniquement (Kokoro n'a qu'une voix française).
- Débit et expressivité réglables ; l'intonation fine (SSML, émotions) n'est pas prise en charge par ces modèles.
- Annulation d'écho fournie par le navigateur : non testée sur haut-parleurs réels (le micro simulé n'a pas d'écho). Sur haut-parleur sans annulation, préférer un casque.
- Mesures prises une seule fois dans un conteneur sans GPU ; à refaire sur PC portable et mobile réels. Aucun test sur Safari/iOS.
- Mémoire : 2 à 2,5 Go pour le navigateur avec tous les modèles ; le profil « léger » vise les appareils < 4 Go mais n'a pas été mesuré sur un vrai appareil modeste.

## 6 bis. Ce que la CI valide, et ce qu'elle ne valide pas

La CI verte (33/33 workflows sur `d94b75d`) prouve seulement les tests automatisés : vrais modèles exécutés dans Chromium sans tête, **micro simulé par un fichier audio**, aucun haut-parleur, aucune caméra physique. Elle **ne constitue pas une validation matérielle**.

| Point | Statut | Qui / comment |
|---|---|---|
| Micro et haut-parleur réels (écho, fin de parole, interruption) | **Non testé** | Humain, PC portable avec haut-parleurs puis avec casque, 10 tours FR + 10 tours EN, noter fin de parole → voix et interruptions réussies |
| Caméra physique (analyse en direct, OCR d'étiquette) | **Non testé** | Humain, webcam et téléphone, étiquette imprimée fictive |
| Safari / iOS, Firefox, Android | **Non testé** | Humain, même protocole ; vérifier AudioWorklet, WebGPU, cache |
| Appareil modeste (< 4 Go) et profil « léger » | **Non mesuré** | Humain, relever mémoire et latence |
| Fiabilité des descriptions SmolVLM | **Insuffisante** (mesuré sur 3 images) | Ne pas présenter comme fonctionnalité fiable |
| Licence eSpeak-NG (GPL-3.0-or-later, embarqué par piper-wasm) | **À examiner par l'équipe avant toute diffusion** | Décision humaine : conserver (code source fourni, sans modification), ou retirer Piper et garder la voix du navigateur |

### Fin de parole : contexte Silero VAD v5 (corrigé le 12/12)

En CI, la phrase JFK était coupée après « what you » alors qu'elle passait en local. Le diagnostic journalisé par la recette (`first_turn`) a montré des probabilités de parole de 0,2 à 0,4 sur le runner contre 0,9 à 1,0 en local, sur le même fichier. Cause : le détecteur envoyait chaque fenêtre de 512 échantillons seule, alors que Silero v5 attend les 64 derniers échantillons de la fenêtre précédente devant chaque fenêtre (implémentation de référence `OnnxWrapper`). Mesuré hors navigateur sur l'enregistrement JFK (médiane des probabilités pendant la parole) :

| Niveau du signal | Sans contexte | Avec contexte |
|---|---|---|
| 100 % | 0,60 | 0,96 |
| 10 % | 0,11 | 0,75 |
| 2 % | 0,02 | 0,47 |

Sans contexte, un micro faible ou atténué par le traitement du navigateur fait chuter la détection et termine le tour trop tôt. Le seuil de WER (0,4) de la recette n'a pas été modifié.

### Fixtures de synthèse déterministes (12/12)

Piper tire un bruit aléatoire à chaque rendu : la même phrase française donnait un WER de 0,29 à 0,41 selon les exécutions (0,412 en CI, seuil 0,4). Les fixtures de la recette sont désormais rendues avec les échelles de bruit à 0 (option `deterministic`, réservée aux rendus hors ligne ; la voix en direct garde la plage 0,4–1,6). Mesuré localement sur 2 exécutions : transcription directe piper-fr 0,118 les deux fois. Le tour de conversation passe en plus par le traitement audio du navigateur (annulation d'écho, réduction de bruit) et reste variable : 0,294 et 0,353, principalement « Lia » entendu « il y a » et « affiche » entendu « à fiche ». La marge sous le seuil est donc faible ; le seuil n'a pas été modifié.

Les résultats de ces tests matériels seront ajoutés ici avec date, appareil, navigateur et mesures ; d'ici là la PR reste en brouillon.

## 7. Déploiement Render

Sur Render, la commande de construction doit exécuter `python scripts/fetch_lia_runtime.py` pour que le moteur local soit disponible. **Ce changement de configuration relève de l'équipe** : il n'a pas été appliqué. Sans lui, l'application fonctionne exactement comme avant (le choix « Lia sur l'appareil » bascule proprement vers la voix du navigateur avec le message « Lia sur l'appareil indisponible »).

## Retour utilisateur — prononciation française (12/12/2026)

Après essai humain local de la branche planning, la prononciation de RoboCare AI et du terme chat a été signalée. Le prétraitement commun aux voix locales et à la voix du navigateur utilise désormais des alias TTS français (Roboquère éyaye ; tchat pour le contexte de messagerie). Le texte affiché et les données ne changent pas ; la voix anglaise n'est pas modifiée et un emploi animal explicite comme « Un chat dort » reste inchangé. Les expressions ambiguës non couvertes ne sont pas remplacées globalement. La recette Chromium vérifie la transformation textuelle ; l'écoute réelle de chaque voix reste nécessaire pour confirmer la prononciation. Aucun déploiement.

## Retour Windows — qualité de génération et identité (12/12/2026)

Le test utilisateur local a confirmé le catalogue des deux modèles Ollama, `assistant_chat_configured=true`, puis une réponse réellement générée par `smollm2:135m`, route A, 3172 ms, arrêt normal. La réponse « Bonjour, tu es-tu-tu? » est incorrecte : transport fonctionnel, qualité conversationnelle non validée. Les questions d'identité simples et explicites sont désormais traitées comme un fait serveur stable en français/anglais, marqué `tool_result`, jamais comme une génération ou une preuve de qualité. Les questions combinées restent dans le chemin normal. Tests HTTP de non-régression ajoutés. Aucun changement de routage A/B ni de benchmark scientifique ; comparaison qualitative des deux modèles encore requise. Aucun déploiement.
