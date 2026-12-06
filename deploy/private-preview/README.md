# Préproduction privée — proposition à ratifier (RCS-91)

**Non déployée.** Cette configuration prépare la même application Python/SQLite que le MVP, sans changer l'interface ni publier son API loopback. Ce n'est pas un IAM institutionnel, une application clinique, ni un serveur de production. Elle est destinée à une démonstration isolée, avec des données synthétiques et des sources publiques de recherche.

## Frontières proposées

Navigateur du testeur → HTTPS (Caddy, réseau IP/VPN autorisé) → backend 127.0.0.1:8765 → SQLite temporaire + lake synthétique. Le proxy seul injecte un secret d'edge distinct. Le backend refuse les hôtes/origines externes, les requêtes sans secret, sans HTTPS attesté ou depuis un client non loopback. Aucun port de modèle IA, aucun service hospitalier, aucune dépense décidée ici.

Les neuf comptes sont provisionnés par le responsable avec des mots de passe aléatoires uniques ; le mot de passe public du prototype est refusé. Le profil de préproduction masque l'accès technique et refuse les jetons d'amorçage ; les sessions restent expirables/révocables et les inscriptions nécessitent une invitation. Aucun secret imprimé, versionné ou intégré dans l'image. Le fichier d'environnement est hors Git, mode 0600. Les sessions et données de démonstration sont perdues au redémarrage.

## Avant toute ouverture réseau

1. Ayoub et équipe ratifient RCS-91, contrôlent le reverse proxy et le réseau privé/VPN, le DNS, le TLS, le coût maximum et le plan de repli. Aucun choix de fournisseur fait à leur place.
2. Responsable provisionne un hôte Linux autorisé et un nom DNS exact, choisit un réseau de test étroit, sans autoriser 0.0.0.0/0 ou ::/0. Le pare-feu interdit les ports du backend ; l'accès TLS est restreint. Le Caddyfile est un exemple à vérifier sur l'hôte.
3. Générer localement `python scripts/create_rcs_preview_credentials.py /chemin/prive/rcs.env --host NOM_DNS_VALIDE`. La configuration initiale contient RCS_PREVIEW_APPROVED=no ; passer à yes uniquement après validation documentée. Ne jamais communiquer les secrets dans Jira, GitHub ou le chat.
4. Construire depuis la racine : `docker build -f deploy/private-preview/Dockerfile -t rcs-private-preview:test .`. Contrôler hors réseau avec `docker run --rm --network none --env-file /chemin/prive/rcs.env rcs-private-preview:test python scripts/run_rcs_private_preview.py --prepare-only`.
5. Après approbation seulement, sur Linux, exécuter le backend en réseau hôte pour conserver l'écoute loopback, sans option -p, et configurer le proxy TLS sur le même hôte. Fournir RCS_PREVIEW_HOST, RCS_PREVIEW_EDGE_TOKEN et RCS_PREVIEW_ALLOWED_CIDR à Caddy via un gestionnaire de secrets ou fichier privé. Le secret d'edge doit être écrasé par le proxy, jamais accepté du client.
6. Recette sur le vrai DNS HTTPS : certificat valide, réseau non autorisé refusé, backend direct inaccessible, mauvais mot de passe public refusé, login par compte privé, droits, média, révocation, redémarrage et retour arrière. Vérifier la rétention des logs et arrêter après l'essai. Aucune URL publique ne doit être annoncée avant cette recette.

Le service WSGI mono-processus est volontairement limité à la démonstration ; des tests de charge, un serveur applicatif de production et une revue de sécurité sont nécessaires pour tout élargissement. Le conteneur ne contient pas automatiquement AI4I ; fournir le CSV épinglé par montage en lecture seule après contrôle des droits et de l'empreinte. Les vidéos externes restent documentaires, chargées à la demande depuis les hébergeurs autorisés.

## Candidats d'hébergement

Render est une option à examiner si un accès et un budget sont autorisés ; ce dossier n'est pas une configuration Render validée. Un hôte Linux privé/VPN convient à cette topologie proposée. Ne pas modifier le projet Azure d'un autre cours pour héberger RoboCare.

## Repli

Arrêter le conteneur et le proxy de test, révoquer les identifiants, supprimer les secrets et les ressources facturables autorisées. Conserver le prototype public statique et le MVP local existant. Aucun changement de décision NO-GO inférence TP08.
