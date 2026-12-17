# Architecture des données hétérogènes et hébergement — décision proposée TP09

Date : 05/12/2026. Périmètre académique non clinique. Complément RCS-43/91/95 et catalogue RCS-26. Ne modifie pas les critères ni le statut des tickets RCS-49/50 déjà terminés.

## État réel
SQLite V1 demeure canonique pour l'ingestion tabulaire AI4I. SQLite synthétique distincte pour le workflow local #53. GitHub Pages #57 est une interface statique fictive, sans connexion au backend ou aux appareils. PostgreSQL V1 de #18 est une traduction en revue, pas une migration ni un stockage multimodal déployé. Les autres sources du catalogue ne sont pas réputées acquises.

## Cible hybride minimale
PostgreSQL pour transactions, inventaire, utilisateurs, interventions, achat/devis, références et métadonnées JSONB. Les fichiers autorisés volumineux restent dans un stockage objet privé, avec URI interne non publique, SHA-256, taille, MIME réellement contrôlé, provenance, version, licence, classification, horodatage UTC si disponible, équipement et périmètre d'accès. Pas de blob massif dupliqué en SQL par défaut. Quarantaine privée pour les objets invalides, sans les rendre accessibles aux modèles ; une entrée non autorisée est refusée avant conservation. Pas de patient, pas de capture de dispositifs réels sans autorisation et procédure spécifique.

| Modalité | Bronze | Silver | Gold / consommation |
|---|---|---|---|
| CSV et séries temporelles | Original et manifeste | Unités, horodatage, fraîcheur, doublons, valeurs absentes, ordre | Parquet partitionné par date/source si justifié, agrégats et splits temporels |
| Audio | Objet original autorisé | Format/codec, échantillonnage, durée, caractéristiques | Features versionnées, modèles dédiés, pas de diagnostic |
| Images/captures | Objet original autorisé | MIME, dimensions, contrôle de contenu et métadonnées | Caractéristiques / dataset J1 spécifique si validé |
| Vidéos | Objet original autorisé | Codec, durée, fréquence ; extraction de frames contrôlée | Features temporelles, pas de stockage ou lecture publique |
| Logs/textes/PDF | Objet original autorisé | Normalisation, suppression des secrets, segmentation, versions | Corpus RAG et index autorisé, citations et ACL |
| Métier | Transactions et audit | Contrôles relationnels et d'état | Vues SQL / indicateurs, sans recopier inutilement |

Bronze/Silver/Gold sont des couches logiques, pas trois bases obligatoires. Bronze immuable sous politique de rétention et suppression autorisée ; Silver valide et conserve les liens de provenance ; Gold est dérivé, reproductible à partir de versions et manifeste. Éviter la fuite train/test par équipement, session, temps, quasi-doublon et dérivés d'un même objet ; gel avant mesures, aucun entraînement sur test. ND != normal, pas de prédiction temporelle depuis AI4I non daté. Les seuils de démonstration abstraits ne valent pas seuils fabricants.

## Choix et alternatives à benchmarker
- PostgreSQL/JSONB + stockage objet + Parquet : cible initiale proposée, nombre réduit de services. PostgreSQL seul est techniquement possible pour plusieurs types mais comparer volume, sauvegarde/restauration, accès partiels, coût et latence avant choix.
- TimescaleDB : extension candidate seulement si requêtes fenêtres temporelles, rétention et débit justifient le coût opérationnel. PostgreSQL standard et Parquet suffisent pour commencer.
- pgvector : candidat pour RAG si corpus et droits validés, comparer recherche lexicale/SQLite ou PostgreSQL, exact vs ANN, Recall@K, latence, isolation par rôle. Base vectorielle séparée uniquement si preuve de besoin.
- Data Lake local (répertoires isolés) pour prototype, objet compatible S3/Azure Blob en cible ; lakehouse/table format optionnel si transactions analytiques nécessaires. Aucun fournisseur choisi ni service facturé.
- Mesures préalables : volume/modalité, objets/s, Mo/s, taux rejet/doublon, P95 ingestion et requête, stockage mensuel/rétention, temps de restauration, coûts complets, provenance, couverture et sécurité. Mesurer sur fixtures autorisées, pas extrapoler à un hôpital.

## Hébergement
A — GitHub Pages : démonstration publique statique (#57), coûts externes ND, pas d'API serveur ou LLM, ni secrets.
B — local privé : MVP SQLite et moteur dédié si autorisé, reproductibilité TP08/09, mode dégradé explicite. Aucun achat requis.
C — cible cloud : front statique éventuellement Vercel ; API métier authentifiée sur service approprié, PostgreSQL et stockage objet privés, moteur isolé, secrets gérés, observabilité, sauvegardes. Comparer réseau, coûts, limites exécution et latence de bout en bout ; Vercel n'est pas proposé comme stockage des médias ni hébergement obligatoire de modèles lourds. Ne pas exposer un backend localhost sur Internet. Pour démonstration académique : A+B ; C conditionnel après revue et budget. Pas de déploiement médical ni transfert réel.
Chemin alerting prioritaire indépendant du LLM. Séparer latence capture→ingestion, traitement→alerte et notification ; assistant documentaire asynchrone ou refus si non prêt. Aucun SLA clinique.

## Critères et dépendances
RCS-43/91 : revue architecture et choix de topologie ; RCS-26/27 : droits et faisabilité des sources ; RCS-49/50 : socle tabulaire acquis à préserver ; extension multimodale à qualifier dans les tickets ouverts existants avant nouvelles tâches ; RCS-38/51/54 : interface métier ; RCS-66/89/90/95 : sécurité, observabilité, coûts, readiness. Les représentations multimodales statiques #57 sont des illustrations, pas des pipelines d'acquisition. Cette décision n'autorise aucun accès à un système hospitalier ni nouvelle dépense.
