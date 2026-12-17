# Incrément multimodal local et décision TP09 — 05/12/2026

RCS-38/43/89/90/95, PR #53. Extension isolée, sans modifier SQLite V1, l'API métier, la vitrine Pages ni les contrats scientifiques. Aucun nouveau ticket ni branche.

## Exécution reproductible
```bash
python -m unittest discover -s tests -p "test_multimodal_demo.py" -v
PYTHONPATH=src python -m rcs.multimodal_demo --out /chemin/prive/rcs-synthetic-lake
```
PowerShell : `$env:PYTHONPATH="src"` puis la seconde commande sans préfixe. Répertoire privé dédié, neuf ou contrôlé, hors Git. Ce n'est pas une API d'ingestion générale : seuls quatre fixtures originales exactement identiques sont acceptées avant écriture ; pas d'upload, patient, réseau, modèle, vidéo ni connexion à une machine. Bronze = bytes adressés SHA-256 ; Silver = manifeste + features ; Gold = synthèse avec les quatre empreintes. Rejeu idempotent sur ce jeu ; refus d'objet altéré. Les écrasements atomiques locaux ne prouvent pas les garanties transactionnelles ou la durabilité d'un data lake distribué. Pas de lecture dans le frontend actuellement.

## Preuves locales exécutées
Python 3.13.5, SQLite 3.46.1, Linux x86_64. 6/6 tests : quatre modalités, provenance, rejeu, refus avant écriture, corruption, benchmark. SHA Git du module : 709c58ec81d661820ba10b2a5d833eb1f976bc70. SHA Git du test corrigé : d37d0618c046d0ece9638851b86b546b85e84497. Premier run GitHub 26/28 : deux workflows échouaient sur l'import rcs ; correctif 1fc400edffb859ac384eae6ef102fa9592819135, test local sans PYTHONPATH 6/6. CI du correctif à vérifier séparément.
Sortie Gold : 4 objets, 1787 octets, SIM-001, 3 points synthétiques moyenne 11, audio 8000 Hz / 0,1 s, image 2×2 pixels, 1 ligne de texte, clinical_status ND, model_inference false.

| Essai | Fichiers écriture ms | Fichiers lecture SHA ms | SQLite BLOB écriture ms | SQLite BLOB lecture SHA ms |
|---|---:|---:|---:|---:|
| 1 | 20.120 | 2.213 | 2.226 | 0.388 |
| 2 | 17.766 | 1.991 | 2.293 | 0.310 |
| 3 | 15.304 | 2.277 | 2.023 | 0.395 |

120 objets et 53610 octets par essai (quatre petits objets répétés 30 fois), DB 77824 octets ; vérification SHA de toutes les lectures. SQLite en une transaction, fichiers en écritures tamponnées sans fsync ; ordre fixe, pas de concurrence, ni index/requêtes analytiques, ni mesure de restauration, ni garantie de durabilité équivalente. Pas de comparaison PostgreSQL/Parquet/cloud. Résultats locaux descriptifs non représentatifs ; conserver SQLite pour le petit MVP ; cible hybride doc 60 à éprouver sur jeux synthétiques plus grands. Aucun coût, CO2e ou gain clinique mesuré.

## Gates TP08/09
- #53 : incrément pour revue ; #57 : prototype statique testé, non publié via cette PR ; aucune connexion automatique à un service localhost public.
- #55 et #56 : deux contrats RCS-92 distincts (src/tp08_service.py et tools/rcs92_inference_service.py), aucun chemin de fichier commun. Elias doit choisir/aligner un contrat canonique et reprendre les garde-fous et tests utiles ; ne pas fermer une PR en supposant qu'elle est dupliquée. Omar relit, Ayoub/Aminata valident frontières et droits. Pas d'activation sans RCS-91.
- RCS-95 : parcours C, NO-GO inférence ; tests locaux métier/stockage disponibles, sécurité de déploiement, charge LLM, reprise LLM, optimisation avant/après et non-régression scientifique ND. RCS-90 : calculateur et registres préparés, heures et tarifs réels non attestés, aucune dépense nouvelle. RCS-13 : matrice déclarative déjà compilée, scores non déclarés ND ; validation par membres et Aminata restante.
- Prochaine extension : tests de volume/taille/concurrence/récupération avec garanties comparables, puis adaptateur API en lecture seule et contrôle d'accès. Les décisions architecture et modèles restent à valider indépendamment. Aucun GO clinique ou statut Jira terminé déduit de ces tests.


## Extension API et interface locale — 05/12/2026

Le panneau multimodal du MVP local lit désormais le résultat réellement produit par le pipeline. La route `GET /api/multimodal` est strictement locale, en lecture seule, sans upload ni appel au modèle. Elle exige le jeton éphémère d'un technicien ou responsable biomédical, de l'organisation DEMO et du service RAD. Pour chacun des quatre objets, le serveur vérifie les bytes Bronze (SHA-256), la fiche Silver et la synthèse Gold contre les fixtures synthétiques approuvées. Absence, altération ou résultat incohérent : 503 et état gris ; pas de réparation automatique ni de prédiction. Le navigateur efface les données au changement de profil et à la déconnexion. Les autres profils ne disposent pas de ce panneau actif.

Reproduction depuis la racine du dépôt, répertoire dédié local hors Git :

```bash
PYTHONPATH=src python -m rcs.multimodal_demo --out /chemin/prive/rcs-synthetic-lake
PYTHONPATH=src python -m rcs.demo_api --lake-dir /chemin/prive/rcs-synthetic-lake
```

Ouvrir http://127.0.0.1:8765 et utiliser le jeton du technicien indiqué dans le fichier temporaire affiché au lancement. Ne partager aucun jeton. L'option `--state-dir` reste compatible et distincte. Sans `--lake-dir`, l'API renvoie 503 pour ce panneau, sans perturber le parcours métier. Sous PowerShell, définir `$env:PYTHONPATH="src"` avant les commandes Python. Ne jamais exposer ce serveur de démonstration ni le répertoire local au public.

Tests ajoutés : 401 sans jeton, autorisations des neuf rôles, refus hors organisation/service, 405 pour écriture, refus d'origine externe, absence/corruption Bronze/Silver/Gold, restauration, lecture HTTP loopback réelle. Recette Chromium enrichie : lecture, affichage de quatre objets, refus de corruption, état gris, récupération, mobile 390 px, effacement à la transition de profil ; parcours métier et rollback précédents conservés. Les résultats d'exécution de ce nouveau SHA doivent être vérifiés dans la CI avant validation indépendante ; aucun PASS visuel présumé.

La PR #57 reste la console publique statique, sans connexion au serveur local. La version authentifiée locale est l'incrément de #53. Pas de vidéo ni de données réelles ; aucun LLM ou DDPM n'est appelé par cette route ; l'intégration scientifique et l'hébergement distant restent hors de ce livrable.


## Portail, sessions et registre des six modalités — 05/12/2026

Prototype public #58 fusionné dans gh-pages (8c5c097) : écran de connexion, inscription de comptes fictifs, journal en mémoire, rôles expliqués, catalogue et preuve AI4I. Recette 47566985969 réussie. Aucune saisie d'identifiants personnels ou mot de passe ; ne pas assimiler ce portail statique à un IAM réel. URL historique conservée ; vérification HTTP publique encore distincte.

MVP local #53 : les jetons d'amorçage locaux permettent au navigateur d'obtenir un jeton de session valable 30 minutes. POST /api/session ouvre, DELETE /api/session révoque ; /api/sessions est réservé à l'administrateur du périmètre DEMO/RAD. Suspension d'un compte révoque ses sessions ; aucun jeton dans le journal. Les anciens clients de test conservent les jetons d'amorçage : ce n'est pas une authentification institutionnelle ni un IAM prêt pour production. Annuaire limité à neuf comptes préconfigurés ; inscription dynamique côté serveur non livrée.

Le catalogue public et `src/rcs/source_catalog.json` distinguent la source effectivement importée des références candidates : audio MIMII/MIMII DUE, image MedEquip30/MVTec AD, vidéo IPAD, logs Loghub, séquences NASA C-MAPSS, texte openFDA et corpus J2. Les données brutes candidates ne sont ni téléchargées ni redistribuées par cet incrément. Droits, contenu, anonymisation et représentativité restent à vérifier avant ingestion. AI4I synthétique industriel ne prouve aucune performance biomédicale.

```bash
python scripts/download_ai4i.py
PYTHONPATH=src python -m rcs.demo_api --ai4i-csv data/raw/ai4i2020.csv
```

/api/ai4i lit uniquement le CSV exact (SHA-256 épinglé), calcule agrégats, labels et 12 observations numériques, sans mutation ni inférence ; /api/sources expose le registre aux techniciens, responsables et administrateurs DEMO/RAD. Fichier absent ou altéré : 503 ; accès non autorisé : 403 ; aucune chronologie fictive issue des identifiants AI4I. Les quatre fixtures multimodales antérieures restent isolées. La vidéo réelle, les logs de machines médicales, les sons et images acquis et le pipeline générique à six modalités restent des extensions à valider. La recette TP09 télécharge le CSV via le script déjà versionné et vérifie son affichage. Vérifier la CI du SHA final avant merge. Pas de nouvelle dépense ni donnée hospitalière.


## Incrément portail local et comptes invités

Le MVP reprend la charte du prototype (barre de marque, écran de connexion, navigation selon métier, panneaux de données et d'administration). Il ne partage ni les sessions ni les données utilisateur de Pages.

- L'administrateur crée une invitation locale à usage unique, valable 10 minutes ; le rôle est décidé côté serveur. Les rôles administrateur et fournisseur ne sont pas attribuables par invitation.
- L'inscription retourne un identifiant synthétique et un jeton d'amorçage aléatoire. Aucun courriel, mot de passe personnel, jeton ou identifiant patient n'est enregistré dans Git ou un journal. Les jetons restent en mémoire, et les champs secrets sont masqués.
- Un jeton de session expire au bout de 30 minutes. La suspension d'un compte invité révoque ses sessions sans suspendre les autres comptes du même rôle. La réactivation ne ressuscite pas les sessions révoquées. Limites de 50 invitations et comptes invités, et 100 sessions.
- Cette fonctionnalité locale ne remplace pas un IAM institutionnel : pas d'identité vérifiée, MFA, SSO, annuaire pérenne, TLS ou déploiement distant.

Depuis la racine du dépôt, sur la branche dev/governance-integration :

```bash
python scripts/run_rcs_mvp.py --download-ai4i
```

Ouvrir http://127.0.0.1:8765 et récupérer les jetons initiaux dans le fichier privé dont le chemin est affiché dans le terminal. Ne jamais les partager. Le lanceur crée un espace temporaire isolé (SQLite et lake synthétique) et ne préserve pas les états au redémarrage. Sans --download-ai4i, aucun téléchargement n'est effectué ; un fichier AI4I absent reste indisponible. `--prepare-only` vérifie les données et le lake sans ouvrir le serveur. Le serveur demeure exclusivement loopback.

Les tests API et Chromium couvrent le parcours d'invitation, le refus de rôle non autorisé, l'expiration, le rejeu, la suspension individuelle et les contrôles historiques. Vérifier la CI du SHA final. Aucun accès hospitalier, budget cloud ni inférence réelle ne découle de cet incrément.


## Actualisation vérifiée — audio, lancement et publication

La PR #60 est fusionnée dans gh-pages au SHA 77d29b5efa69d9a1edca7aefdda45b8afaf99864. Recette [47569579935](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47569579935) et contrôle HTTPS [47569701443](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47569701443) réussis. L'URL historique est conservée. Le lecteur public charge deux WAV MIMII issus du sous-ensemble WSU, CC BY-SA 4.0, auteurs et transformations indiqués dans la fiche de données. Le premier contrôle navigateur a classé deux URL blob locales comme externes ; le correctif les distingue des requêtes HTTP externes. Le test d'absence de réseau externe reste présent.

Le MVP #53 au SHA c9c035569daed9f77bf5c9b246b05d316f80167c a réussi les 28 workflows, dont [recette TP09 47569271760](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47569271760) : 15 captures, 8 transitions, démarrage --prepare-only, comptes invités, révocation, AI4I acquis (10 000 lignes, 339 labels de panne), lecture de deux WAV de 10 s et refus de corruption du lake. Les sons MIMII sont industriels non médicaux ; seules deux observations, aucune validation d'un détecteur. Les logs Loghub (2 000 lignes, 1 920 INFO et 80 WARN) sont exposés en agrégats, pas en messages bruts. Image/vidéo externes, séries réelles et ingestion générique restent à traiter avec Omar ; aucune preuve de données hospitalières. L'inférence réelle est bloquée par les prérequis RCS-91/92.

## 06/12/2026 — bibliothèque biomédicale et confort acoustique

PR #53 et #63 : les vidéos documentaires sont lisibles dans les cartes de la plateforme, sur clic explicite. IRM : https://www.youtube.com/watch?v=tHdIv0sUJRI (MRIPETCTSOURCE). Pompe : https://www.youtube.com/watch?v=tXhrgg35F_4 (B. Braun Colombia, Infusomat Space). CT : https://commons.wikimedia.org/wiki/File:CT-Rotation.ogv (Hellerhoff avec R. Markwitz, CC BY-SA 3.0, 90,44 s sans piste audio). Les deux premières sont des lecteurs officiels hébergés par YouTube, non des fichiers acquis ni des datasets ; le troisième lecteur natif accède au fichier Commons, sans copie dans Git. L'accès peut dépendre de l'hébergeur, du navigateur et d'Internet. Aucun média externe chargé automatiquement avant l'action explicite. La preuve d'intégration des cartes ne certifie pas la lecture chez l'hébergeur, la présence du logo ou le bruit exclusif des machines. Les fixtures et tests CNC sont uniquement techniques et ne constituent pas une preuve biomédicale.

Gain de lecture MIMII commun ×12 (21,58 dB), copie PCM 16 bits bornée, crêtes après gain 0,4200 et 0,2952 ; le volume initial du lecteur est 0,35, modifiable. L'utilisateur peut revenir au fichier d'écoute original. Les mesures et empreintes des fichiers bruts restent inchangées. Aucun effet sur les seuils ou modèles.

## 06/12/2026 — deux fichiers biomédicaux natifs

Acquisition et décodage : [47610762071](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47610762071). CT-VID-01 : Hellerhoff avec R. Markwitz, CC BY-SA 3.0, 90,44 s sans audio, SHA-256 original d86a58b77de0966ff3c103687a9b2643b43a6111e2edbdac64e0f51cea46af9c ; dérivé VP9 640 × 480 dde6840b860a861c33eae62430dc6eb7790db1cc0b8454f8542d281d95046a14. MRI-PHANTOM-01 : Biomedizinische NMR Forschungs GmbH, CC BY-SA 3.0, fantôme mécanique hors scanner dans antenne de tête, 10 s, vidéo VP9 270 × 480 et audio Opus stéréo 48 kHz ; SHA-256 original 8d8e0f7065608b5a9e6622643db0d53ff62a054f6384770dc12ff985bcb036ff ; dérivé 9c20ec38e90c339477ab6b885b8eb1a6ffa1a09c1280d00b777919049d8fadba. Sources Commons, attribution et licence dans les lecteurs et fichier media/ATTRIBUTION.md. Transcodage et redimensionnement uniquement, aucune piste ajoutée. Contact sheets inspectées (CT 1 image/s ; fantôme 2 images/s) sans personne visible ; audio non écouté intégralement, bruit exclusif et marque non certifiés. Usage documentaire, aucun label de panne ni donnée clinique. Dérivés versionnés sur les deux branches par transfert ponctuel vérifié, workflow d'écriture retiré après usage. Deux autres lecteurs officiels hébergés restent optionnels. Aucun changement de charte ni connexion.

## 06/12/2026 — supervision par machine et profils métier

PR #53 (MVP) et #65 (Pages) : huit équipements SIM, neuf tableaux de bord métier, vue transverse administrateur en lecture seule et contrôles côté serveur. Les rôles techniques consultent le parc ; médecin/manipulateur voient les deux équipements radiologie, sage-femme les deux équipements maternité/néonatologie ; finance, achats et fournisseur ne reçoivent pas les flux techniques. Les actions de validation restent séparées. Le périmètre est un scénario synthétique unique DEMO/RAD, non un annuaire clinique réel.

Le rejeu borné expose huit points par machine, heure d’événement et réception UTC synthétiques, délai synthétique, indice abstrait, journal et statut ; une donnée absente n’a ni réception ni latence et reste grise. Mesures distinctes : traitement réel de la génération côté serveur et aller-retour HTTP côté navigateur (MVP), calcul local dans Pages. Latence de capteur réel, fraîcheur réelle, marque réelle du parc et prédiction restent ND. Pas de flux hospitalier ni de commande de machine. Audio de test généré, MIMII réel amplifié séparé, deux WebM documentaires natifs ; capture synthétique du graphe et extraction de frame documentaire. Les trois photos licenciées SIM-001, SIM-002 et SIM-005 sont réellement incluses ; acquisition 47613736113, transfert 47613893967 / 47613898138. Cinq autres photos candidates non acquises (HTTP 429), attribution/empreintes dans media/ATTRIBUTION.md. Pas de substitution d’image entre familles.

Render : workspace My Workspace détecté, sélection explicite du workspace par le responsable requise avant toute création de service. Aucun hébergement, coût ni URL distante créé ; le dossier préproduction reste une proposition RCS-91 à ratifier. Pas d’inférence réelle. Le contrôle HTTPS post-publication de la nouvelle version doit être adapté avant fusion de #65 ; la v8 publique reste stable.
