# GitHub Pages — source unique de publication (RCS-46)

**Source de référence du site vitrine : branche `gh-pages`, dossier racine `/(root)`.** La configuration active doit encore être confirmée dans **Settings → Pages** ; la présence de la branche ne prouve pas à elle seule que la publication est activée.

## Décision de structuration prise en compte après la revue d'Ayoub (23/11/2026)

- Les fichiers `docs/index.html`, `docs/landing.css` et `docs/landing.js` ont été **retirés de la PR #1** pour éviter deux copies concurrentes du site web.
- Les deux SVG `docs/assets/robocare-hero-animated.svg` et `docs/assets/architecture.svg` restent dans `main` après fusion, uniquement pour les illustrations de `README.md` et la documentation.
- La branche `gh-pages` héberge les fichiers de la vitrine à la racine : `index.html`, `landing.css`, `landing.js` et les assets correspondants.
- **Ne pas sélectionner `main /docs`** comme source Pages : cela réintroduirait une deuxième source de publication.
- Une correction future du site doit passer par la branche `gh-pages` avec revue, sans recopier toute la vitrine dans `main`.

## Vérifier la publication

1. Ouvrir le dépôt dans GitHub → **Settings → Pages**.
2. Dans **Build and deployment**, vérifier **Deploy from a branch → gh-pages / (root)**.
3. Consulter l'URL fournie par GitHub Pages, puis mettre à jour le champ **About → Website** si elle est effectivement publiée.
4. Contrôler manuellement sur navigateur le rendu responsive, les onglets et les animations réduites. Ce contrôle d'interface du site publié est distinct des tests GitHub Actions de la PR #1.

Adresse attendue mais **non vérifiée** : `https://gemimaondele.github.io/Generative-ai-and-diffusion-models-project/`.

## Tests dans PR #1

Le workflow `.github/workflows/pages-readiness.yml` vérifie maintenant : absence des trois copies du site dans `docs/`, présence/validité des SVG du README et documentation de la source unique de publication. **Il n'effectue aucun déploiement** et ne prétend pas tester le HTML/CSS/JS de la branche indépendante `gh-pages`.

## Sécurité et périmètre

Site institutionnel de démonstration uniquement. Aucune collecte de données personnelles ou médicales, aucun secret ni connexion à un équipement. Les validations scientifiques (diffusion, Multi-LLM et maintenance biomédicale) ne sont pas implicites dans la publication d'une vitrine.

Référence : [Documentation officielle GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).

## Extension interactive TP09 — 05/12/2026

La [PR #57](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/57) cible exclusivement `gh-pages`, depuis la branche temporaire `review/rcs-pages-platform`. Elle préserve la vitrine et les quatre vues historiques. La console `platform/` offre 10 modules et 9 profils simulés : parc, données multimodales, alertes/interventions, achats/devis, assistant documentaire, modèles/datasets, LLMOps, FinOps, administration. Huit transitions métier, quatre états avec ND distinct de normal, 8 équipements inventés, aucun LLM ni système médical connecté. La sélection des rôles n'est pas une authentification ; état en mémoire, aucune collecte de données réelles. Le MVP local persistant (#53) reste distinct et impose ses propres contrôles serveur.

La [recette CI 47553750872](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47553750872), sur 0e96018, a réellement réussi : 6 tests unitaires, 8 transitions, 11 captures Chromium, 0 erreur JavaScript, 0 requête externe et contrôles responsive. Le commit 0ac437f4e555333492c31118bc78343ed46ff74b complète l'affichage des séries/qualité et l'association visuelle au dossier équipement. Sa [recette 47553958441](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47553958441) est réussie : 6 tests, 8 transitions, 11 captures, 0 erreur JS, 0 requête externe et contrôles responsive. Artifacts 15946354831 (captures), 15947370440 (sources), rapport versionné evidence/tp09_pages_platform_47553958441.json. Ne pas déclarer la version publique mise à jour avant fusion et contrôle Settings/Pages. Revue indépendante Aminata (UX), Ayoub (publication/sécurité), Omar (données/achats), Elias (IA). Aucun nouveau ticket ni modification de main ou gh-pages directement.
