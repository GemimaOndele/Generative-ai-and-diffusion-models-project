# 98 — Refonte UX/UI de RoboCare Sentinel (identité, accueil, connexion, espaces métiers)

Jira : RCS-43 (refonte UX/UI), RCS-10 (authentification). Branche : `dev/data-benchmark`
(branche permanente d'Omar, qui consolide #75 → #80, #83, #18, #25, #50, #51, #52, #66).
Point de départ : commit `590109a` de la PR #83, comme demandé par le cahier de refonte.

## 1. Identité visuelle

| Élément | Choix |
|---|---|
| Couleurs | primaire `#163B45`, accent `#287C78`, fond `#F5F7F9`, surface `#FFFFFF`, texte `#25313B` (moodboard) |
| Typographie | Inter variable 5.3.2 auto-hébergée (`/brand/inter.woff2`, SIL OFL, SHA-256 vérifié au démarrage), repli Roboto / système |
| Logo | marque originale : trois tuiles dont l'espace vide forme une croix, pastille d'accent (capteur). `src/rcs/ui/brand/` (couleur, inverse, monochrome, logo complet) |
| Styles | `src/rcs/ui/rcs_brand.css` chargé après l'ancien CSS ; aucun dégradé, aucune `@keyframes` (vérifié par test) |
| Icônes PWA | `icon-192.png`, `icon-512.png`, manifeste `theme_color #163B45` |

La CSP stricte est conservée ; seule la directive `font-src 'self'` est ajoutée.

## 2. Accueil public

- Supprimés : vidéo de fond, « Pause vidéo », « Scène suivante », contrôle du son.
- En-tête réel (logo, Solution, Fonctionnalités, Métiers, Assistance, « Se connecter »), menu mobile, pied de page
  (aide, confidentialité, mentions légales académiques, crédits photo).
- Photos déjà présentes et sous licence (`media/ATTRIBUTION.md`) : échographe SIM-003 (CC BY 2.0),
  IRM SIM-004 (CC BY-SA 4.0, affichée en faible opacité car un logo constructeur est visible). Crédits affichés.

## 3. Connexion unifiée

- Un seul formulaire : « Adresse e-mail ou nom d'utilisateur » + mot de passe. Le formulaire séparé
  « Comptes de test » et la liste déroulante des 9 profils sont supprimés ; aucun mot de passe de démonstration
  n'apparaît dans la page.
- Le rôle est déterminé par le serveur à partir du compte (aucun choix de rôle côté client).
- Les 9 comptes de démonstration ont une adresse sur le domaine réservé `demo.robocare.test`
  (RFC 2606, non routable) : on n'invente pas d'adresse réelle, comme l'exige le cahier.
- Un nom ou un prénom n'est jamais un identifiant de connexion (règle du cahier).
- Message d'erreur neutre « Identifiant ou mot de passe incorrect. » ; identifiant ≤ 254 caractères,
  mot de passe ≤ 128 ; identifiant invalide → 400.
- Inscription, vérification, récupération et réinitialisation par e-mail (si le fournisseur géré est configuré),
  demande de compte et invitation restent disponibles, regroupées derrière « Créer un compte » / « Mot de passe oublié ? ».
- Prénom et nom : affichés dans le profil (`GET /api/profile/account`) et modifiables via
  `POST /api/profile/identity` pour les comptes à mot de passe de l'organisation DEMO.

**Limite :** prénom et nom sont gardés en mémoire jusqu'au redémarrage (`"persistence":"memory_until_restart"`).
Une colonne PostgreSQL demanderait une migration distante, exclue par le cahier ; c'est une décision d'équipe.

## 4. Espaces des 9 métiers

- Navigation regroupée : « Mon activité » (tableau de bord, dossiers et interventions, planning, équipements,
  stock et achats, messages, RoboCare AI), « Espace technique » (données et modèles, observabilité,
  administration), « Compte » (ma session). Les entrées restent filtrées par les permissions existantes.
- Tableau de bord en trois vues : « Priorités » (défaut : actions principales du métier + indicateurs prioritaires),
  « Tous les indicateurs », « Analyses graphiques ».
- « Actions principales » ordonnées par importance métier pour chaque rôle, uniquement si la permission existe.
- Mobile (≤ 600 px) : barre d'onglets en bas, en-tête compact. Tablette (≤ 1024 px) : grilles réduites.

## 5. RoboCare AI

Barre de titre avec « Fermer », suggestions en puces, zone de saisie avec outils (joindre, caméra, micro, voix,
écoute, interruption), réglages vocaux et étude regroupés en pied de panneau. Fonctions inchangées
(OCR, voix et vision sur l'appareil, repli serveur).

## 6. Fonctions conservées

Authentification, permissions, données, supervision, maintenance prédictive, planning, QR, interventions,
stock, achats, Stripe (mode test), traçabilité, historique confidentiel par périmètre, modèles d'IA.
Aucune route supprimée, aucune règle d'autorisation assouplie, aucun test neutralisé : deux tests qui encodaient
l'ancienne exigence (liste de comptes de démonstration visible) ont été remplacés par l'exigence inverse.

## 7. Preuves

- `tests/test_rcs_refonte_ui.py` (6 tests) : 9 comptes par identifiant et par e-mail, erreurs neutres,
  profil, demande de compte, ressources de marque et CSP, absence de vidéo, de mot de passe, de dégradé.
- Pytest complet : 627 réussis (hors test Streamlit, dépendance absente en local).
- Recettes Chromium adaptées au nouveau parcours (`#open-login`) et réussies : UX-01, UX-02, UX-03, UX-04,
  planning, navigation professionnelle, démo plateforme, Render, Lia OCR, Lia voix/vision.
- Captures avant/après : `robocare/refonte/avant|apres/` dans les fichiers du projet.

## 8. Points ouverts

- La PR #85 (système de design React + Vite) recouvre une partie de cette refonte : à arbitrer en équipe.
- Déploiement Render : seulement après validation (non effectué).


## 9. Arbitrage d'architecture UI — proposition de convergence du 16/12/2026

**Décision proposée à ratifier par les responsables produit et technique : React devient la couche de présentation progressive ; le backend, les règles métier, les permissions et les parcours existants restent canoniques.**

### Répartition des responsabilités

- **PR #86 — socle métier et refonte fonctionnelle** : conserve l'authentification, les sessions, les contrôles d'accès côté serveur, les API, les workflows métier, les recettes UX et les écrans existants. Elle reste la référence fonctionnelle.
- **PR #85 — couche React** : apporte Vite, les tokens, les composants partagés et la barre de navigation/commande. Elle ne crée aucun droit, ne remplace aucun endpoint et ne duplique aucune règle métier.
- **Migration incrémentale** : un écran peut migrer vers React seulement si son contrat DOM/API, ses neuf profils, ses permissions, son clavier et ses tests de non-régression sont conservés. Pas de réécriture globale en une seule PR.
- **Compatibilité temporaire** : les écrans historiques restent servis pendant la migration. Les composants React se montent sur des points d'entrée explicitement identifiés ; aucun accès direct à une donnée ou action métier ne contourne l'API.
- **Déploiement** : aucun changement de commande Render ni déploiement n'est déclenché par cet arbitrage. Le build React doit être intégré dans le pipeline de build après revue et validation du propriétaire du déploiement.

### Ordre de convergence

1. Revue indépendante de #85 : build reproductible, accessibilité clavier/lecteur d'écran, montage/démontage React, absence de régression des contrôles historiques.
2. Revue indépendante de #86 : sécurité des routes, authentification/permissions, workflows et recettes des neuf profils.
3. Intégrer le socle #85 dans la branche d'intégration #86 en résolvant explicitement les conflits dans demo_roles.html, demo_roles.js et demo_api.py ; ne pas écraser l'une des deux implémentations.
4. Exécuter la CI complète et les recettes UX sur le HEAD convergé ; faire approuver ce SHA exact par des reviewers qui ne sont pas auteurs du changement.
5. Le responsable produit/technique ratifie le choix et l'ordre de migration avant de sortir les PR du brouillon.

### Critères de sortie

- Un seul propriétaire par règle métier et par contrôle d'accès : le backend existant.
- Aucun doublon de navigation ou de gestion d'état entre React et l'ancien script.
- Aucun profil ne voit un module non autorisé ; aucun endpoint ne devient plus permissif.
- Tests de build, tests Python, tests UI et recettes des neuf profils verts sur le même SHA.
- Reviewer indépendant et décision d'équipe enregistrés.

**Statut : proposition d'architecture, non ratifiée.** Les HEAD actuels des PR #85 et #86 sont verts séparément, mais ils n'ont pas encore été intégrés/testés ensemble. Cette section ne vaut ni approbation humaine ni autorisation de déploiement.


## 10. Correctifs de sûreté du profil — 16/12/2026

Revue de coordination : le verrou d'identité du wrapper WSGI durable est désormais réentrant pour éviter une attente sur soi-même lors de la modification du nom. Les noms d'une demande de compte restent associés à son identifiant de demande jusqu'à décision ; un rejet ne laisse plus de nom rattaché à un identifiant réutilisable. Les champs non textuels sont refusés. Trois tests synthétiques (dont wrapper durable avec état simulé, sans réseau) couvrent ces points. Aucune migration, persistance distante du nom ni recette PostgreSQL physique revendiquée par ce changement. Les noms restent en mémoire, conformément à la limite du §3.

## 11. Écarts du cahier comblés (16/12/2026)

- **En-tête et pied de page** : ajout de la section « À propos » (équipe, mode démonstration, transparence) dans l'en-tête, le menu mobile et le pied de page. Ajout d'un bloc « Contact » : administrateur de l'espace ou tickets du dépôt GitHub. Aucune adresse e-mail publique n'est inventée, et l'exemple `prenom.nom@hopital.fr` a été retiré du champ de connexion.
- **Fil d'Ariane** (§4) : « Mon espace › rubrique › détail ». Le niveau « détail » s'affiche quand une fiche équipement est ouverte (évènement `rcs:detail`). `#nav-current` est conservé pour les recettes existantes. Sur mobile, la barre d'onglets du bas tient lieu de navigation.
- **3 à 5 indicateurs par défaut** (§4) : la vue « Priorités » complète les signaux « à traiter » avec les indicateurs essentiels du périmètre (dossiers, maintenance, parc), jamais une estimation. Résultat mesuré : 3 à 5 indicateurs pour chacun des 9 profils.
- **FR/EN côté public** (§6) : bouton EN/FR dans l'en-tête des pages publiques (accueil, connexion, pied de page). Le choix est conservé dans le navigateur. Une fois connecté, la langue du profil s'applique.

### Tableau des exigences du cahier

| Exigence | État |
|---|---|
| Logo original, variantes, favicon, PWA, tokens | Fait (§1) |
| Accueil sans vidéo ni carrousel, sans jargon technique | Fait (§2) |
| En-tête Solution, Fonctionnalités, À propos, Assistance, Se connecter | Fait (§11) |
| Pied de page : contact, aide, confidentialité, mentions, crédits | Fait (§11) |
| Connexion unique, rôle déterminé par le serveur, 9 comptes | Fait (§3), testé |
| Nom et prénom à l'inscription et dans le profil | Fait. Conservés en mémoire uniquement (limite §3) |
| Google/Microsoft et vérification e-mail seulement si configurés | Fait (masqués sinon) |
| Navigation latérale, barre mobile, fil d'Ariane | Fait (§4, §11) |
| 3 à 5 KPI par défaut, détails à la demande | Fait (§11) |
| Espace technique séparé | Fait (§4) |
| Assistant : bouton discret, états honnêtes, prononciation | Fait (§5) |
| 360, 768 et 1440 px, clavier, contraste AA, thème sombre | Fait : recettes axe-core sans violation serious ni critical |
| FR/EN | Fait pour l'espace connecté et les pages publiques |
| Harmonisation fiches, planning, stock, achats, paramètres | Partiel : tokens et composants communs appliqués, pas de refonte écran par écran (voir §9, #85) |
| Revue humaine Gémima/Aminata, acceptation visuelle | À faire par l'équipe |
| Déploiement Render | Non effectué (approbation requise) |

## 12. Corrections du 16/12/2026 (retours d'Omar et d'Aminata)

- **Connexion et création de compte** : le logo ne figure plus dans le formulaire. Sur ordinateur, il est placé dans le panneau de gauche, en version inversée, au-dessus de la photo, avec le titre, le sous-titre et la liste d'atouts cochés, comme sur la maquette. Le formulaire est seul à droite. Sur tablette et mobile, le panneau est masqué : le logo reste dans l'en-tête, au-dessus du formulaire. La variante `mark-inverse.svg` a maintenant des tuiles blanches, conformément à sa fonction.
- **Prononciation** : en français, la synthèse vocale dit « Robotquère éyaye » pour « RoboCare AI », et « Robotquère » pour « RoboCare » seul. Le texte affiché et la voix anglaise ne changent pas. Test : `tests/test_rcs_speech_alias.py`.

## 13. Fidélité à la maquette du cahier (16/12)

Demande d'Omar (16/12 12:32) : reproduire la maquette du cahier, pas s'en inspirer. Audit point par point et état après correction. Captures côte à côte : `/mnt/project-files/robocare/refonte/maquette_vs_app/` (1 identité, 2 accueil, 3 connexion, 4 tableau de bord, 5 mobile, plus les 9 espaces).

| Élément de la maquette | Avant | Après |
|---|---|---|
| Logo : croix médicale formée de deux maillons entrelacés (sarcelle + bleu pétrole) | carreaux + cercle | redessiné en SVG plat (`brand/mark.svg`), 3 variantes : couleur, blanche sur fond foncé, monochrome ; signature avec « Superviser. Anticiper. Maintenir. » (`brand/logo-signature.svg`) |
| Palette #163B45 / #287C78 / #F5F7F9 / #FFFFFF / #25313B, Inter | déjà conforme | inchangée |
| En-tête : Accueil (souligné) · Solution ▾ · Fonctionnalités · Tarifs · À propos + Se connecter (contour) + Créer un compte (plein) | Solution/Fonctionnalités/Métiers/À propos/Assistance, pas de Tarifs ni « Créer un compte » | conforme ; Métiers et Assistance passent dans le menu Solution ▾ et le pied de page ; nouvelle section Tarifs (démonstration gratuite, Premium en mode test Stripe, aucun paiement réel) |
| Héros : titre, phrase exacte, « Se connecter → » + « Découvrir la solution », photo à droite avec découpe oblique | photo encadrée, autre texte | conforme (texte exact, découpe oblique sans dégradé) |
| Bandeau des 4 atouts posé sous le héros | 4 cartes au texte différent | conforme (titres, sous-titres et icônes de la maquette) |
| Connexion : panneau photo + titre + 4 promesses cochées ; formulaire blanc, icônes utilisateur/cadenas, œil, « Mot de passe oublié ? » sous le champ, « Vous n’avez pas de compte ? Créer un compte » | carte, bouton « Afficher », lien au-dessus du champ, 3 promesses | conforme ; textes exacts |
| Icônes métier : jauge, écran + tracé, calendrier, outils, cartons, chariot, histogramme | autres pictogrammes | conformes dans la navigation |
| Tableau de bord (fig. 4) : « Bonjour, … », « Voici les actions qui nécessitent votre attention. », bouton d'action principal, cartes sobres, « Interventions à traiter » (tableau), « Planning du jour » | titre de pilotage, cartes à liseré coloré, pas de tableau ni de planning du jour | conforme pour les 9 rôles, données réelles du serveur (dossiers et créneaux du périmètre) |
| Mobile (fig. 5) : titre compact, action principale pleine largeur, indicateurs en lignes, barre de navigation basse | cartes empilées | conforme |

### Écarts qui restent, et pourquoi

1. **Photos** : celles de la maquette sont générées et ne sont pas réutilisables. Depuis le 16/12 (section 14), l'accueil montre des scènes hospitalières réelles sous licence libre (vidéo muette en boucle) ; la connexion garde le moniteur patient (SIM-007, CC BY-SA 4.0).
2. **Logo dans le formulaire de connexion** : volontairement absent (décision d'Aminata et d'Omar), placé en haut du panneau photo.
3. **Dégradé du logo** : la maquette montre un léger dégradé sarcelle ; le cahier interdit les dégradés, d'où des aplats aux couleurs de la palette.
4. **Boutons Sombre et EN** dans l'en-tête public : absents de la maquette mais exigés par le cahier (thème sombre, version anglaise) ; affichés en discret.
5. **Bandeau de rôle avec « Se déconnecter »** dans l'espace connecté et les onglets Priorités / Tous les indicateurs / Analyses graphiques : absents de la fig. 4, conservés parce qu'ils portent la déconnexion, la vue complète des indicateurs et les graphiques exigés ailleurs dans le cahier.
6. **Colonne « Priorité » du tableau** : l'API des dossiers ne fournit pas de niveau de priorité ; la colonne n'est pas inventée. Le tableau affiche Dossier, État, Action.
7. **« Supervision en temps réel »** : texte exact de la maquette ; la préproduction n'utilise que des données fictives, ce que rappellent le pied de page, la connexion et la section À propos.

## 14. Accueil : scènes hospitalières à la place des appareils (16/12/2026)

Retour d'Omar : l'accueil montrait un appareil (respirateur) au lieu de l'hôpital et de ses soignants, comme sur la maquette.
Le héros garde la mise en page de la maquette (texte à gauche, média à droite avec découpe oblique, bandeau des quatre atouts),
seul le média change.

- **Média** : vidéo muette en boucle de 17,5 s, montée à partir de quatre photographies réelles (aucune image générée) :
  échographie d'une patiente, auscultation au stéthoscope en chambre, mammographie, bloc opératoire. Fondu enchaîné et
  léger zoom ; la dernière image revient sur la première pour une boucle sans saut.
- **Poids** : `HOSP-HERO.webm` (VP9, 1280×800) 790 Ko, `HOSP-HERO.mp4` (H.264, repli Safari) 907 Ko,
  affiche `HOSP-HERO.jpg` 63 Ko. Auto-hébergés, servis avec contrôle de taille et SHA-256 (`HERO_MEDIA`, `demo_api.py`)
  et lecture par plages d'octets ; aucun hébergeur externe.
- **Accessibilité** : pas d'attribut `autoplay` ; le script ne lance la lecture que sans préférence « mouvement réduit »
  ni économiseur de données ; sinon l'affiche fixe reste affichée. Bouton Pause / Lecture toujours présent (WCAG 2.2.2).
  `aria-label` et texte de description (FR/EN) décrivant les quatre scènes ; image de repli avec `alt`.
- **Crédits** : mention courte sur le média (« Photos : Wikimedia Commons · crédits ») qui ouvre les Crédits médias du
  pied de page ; détail et empreintes dans `src/rcs/ui/media/ATTRIBUTION.md`. La photo d'échographie étant CC BY-SA 4.0,
  la vidéo dérivée est diffusée sous CC BY-SA 4.0.
- **Preuves** : captures `refonte/apres/accueil_*.png` (ordinateur, mobile, anglais, mouvement réduit) et test
  `tests/test_rcs_render_preview.py` (types, tailles, plage d'octets via `/connexion/media/`).
