# Render — préproduction académique privée (RCS-91)

**Préparation, pas un déploiement.** Le propriétaire a autorisé My Workspace, uniquement sans dépense payante non autorisée. Render Free expose un domaine public HTTPS, non un réseau privé. L'accès applicatif exige une clé aléatoire distincte, puis un compte métier privé. La passerelle refuse les chemins API et médias sans cookie signé Secure, HttpOnly et SameSite=Strict ; le backend conserve ses permissions par rôle et interdit les identifiants de démonstration publics. Le service reste mono-processus, synthétique, sans IA live ni AI4I téléchargé.

## Configuration candidate
- Web Service Python, plan Free, Frankfurt, branche dev/governance-integration, auto-deploy désactivé.
- Node : 22 (fichier `.node-version`).
- Build : `npm install --no-audit --no-fund && npm run build:ui && python -m compileall -q src scripts`.
- Start : `python scripts/run_rcs_render_preview.py`.
- Le build produit `src/rcs/ui/dist/app.mjs` et `app.css` ; le démarrage refuse de servir l’ancienne interface si ces deux artefacts sont absents. Après fusion, mettre à jour explicitement la commande Build du service Render ; aucun déploiement automatique n’est déclenché par cette PR.
- Render fournit PORT et RENDER_EXTERNAL_HOSTNAME. Health public minimal /healthz.
- RCS_RENDER_APPROVED=yes seulement après validation sécurité et budget ; RCS_RENDER_ACCESS_KEY (43+ caractères aléatoires) et RCS_PREVIEW_PASSWORDS_JSON (neuf secrets uniques aléatoires de 32+ caractères, noms admin, responsable, technicien, medecin, manipulateur, sage-femme, finance, achats, fournisseur) exclusivement dans Environment Render. Ne jamais les publier. Générer localement avec secrets.token_urlsafe(32).
- Pas de disque ni base payants ; SQLite, sessions et lake éphémères, perdus lors d'un redémarrage ou spin-down.

## Conditions d'ouverture
Vérifier quota partagé et absence de dépassement facturable (Render Free ne garantit pas zéro frais de bande passante/build), accès dépôt, validation de la frontière par Ayoub/Aminata, recette HTTPS réelle incluant redirection HTTP, origine, cookie, faux jeton, neuf rôles, vidéos et révocation. Aucun GO clinique ou inférence RCS-92. Ne pas modifier Healthpredict-AI.

Documentation fournisseur : https://render.com/docs/free ; https://render.com/docs/web-services ; https://render.com/docs/faq.

Retour arrière : suspendre uniquement le service RoboCare, révoquer secrets, conserver Pages stable et MVP local. Ne pas maintenir artificiellement le service éveillé.
