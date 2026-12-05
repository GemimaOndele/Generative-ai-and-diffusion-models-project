# RCS-43 — Architecture consolidée : socle, incrément et cible

## État de référence — 05/12/2026

Les diagrammes séparent les composants intégrés dans main (a660eac), les contributions non fusionnées et les interfaces cibles. La PR #24 a été approuvée par Omar et Elias sur 9d90b6d ; cette revue porte sur l'architecture v1 et non sur les compléments ci-dessous.

```mermaid
flowchart LR
    subgraph POC["AS BUILT — socle intégré"]
      CSV["AI4I industriel, non médical"] --> V["Contrat et validation"]
      V --> Q["Quarantaine"]
      V --> DB["SQLite V1"]
      DB --> ST["Streamlit mesures/anomalies"]
      DB --> H["Alertes / décision humaine / audit"]
      F["Fixtures fictives"] --> L["API locale et monitoring 4 vues"]
      S["Signaux artificiels"] --> J1["DDPM NumPy exécuté en CI"]
      T["Fixtures documentaires"] --> J2["Orchestrateur testé en mode démo"]
    end
    subgraph INC["Incréments en revue — non fusionnés"]
      DB -. export en lecture seule .-> A["PR 32 monitoring AI4I"]
      U["PR 53 rôles et interface locale"] --> W["Workflow synthétique mémoire ou SQLite dédiée"]
      U --> P["Précontrôle qualité"]
      U --> M["Monitoring API et audit persisté"]
      UI["PR 57 console Pages statique fictive"]
      DB -.-> I["PR 53 historique lecture seule"]
      C["PR 18 MCD et portage SQL V1"]
    end
```

Aucun lien direct entre les signaux artificiels J1 et une alerte hospitalière réelle n'est attesté. Aucun appel de LLM réel, aucun achat ni commande d'appareil n'est démontré par la réussite des tests logiciels.

```mermaid
flowchart LR
    US["Utilisateurs habilités"] --> GW["Interface et API authentifiée"]
    GW --> POL["Contrôles identité, rôle, objet, état"]
    POL --> B["Modules métier"]
    B --> PG["PostgreSQL / JSONB"]
    SRC["Sources autorisées"] --> BR["Bronze / objet / provenance"]
    BR --> SI["Silver / validation / quarantaine"]
    SI --> GO["Gold / Parquet / splits"]
    GO --> PG
    GO --> IA["J1 / J2 / RAG"]
    B --> IA
    IA --> VAL["Contrat de sortie et revue humaine"]
    VAL --> B
    B --> OBS["Monitoring, traces, FinOps"]
    IA --> OBS
```

## Décisions et frontières

| Axe | Décision / limite |
|---|---|
| Organisation | Monolithe modulaire métier et moteur d'inférence isolé. Pas de microservices distribués obligatoires pour le MVP. |
| Stockage | SQLite demeure canonique V1 ; PostgreSQL/JSONB + objet + Parquet est la cible actée le 24/11. Pas de migration effective revendiquée. |
| Interfaces | HTML/JS et Streamlit pour les preuves locales ; FastAPI et moteur Ollama via réseau privé sont candidats au TP08, pas le serveur WSGI démo. |
| Trust boundary | Identité vérifiée côté serveur ; scope service/établissement et état métier ; sources non fiables isolées, sortie IA contrôlée ; secret hors Git. |
| Défaillances | Quarantaine sur entrée invalide ; abstention si source absente, accès interdit, sortie invalide, budget atteint ou moteur indisponible. |
| Observabilité | Identifiants de corrélation, statut, refus, latence, version et provenance. Pas de prompt brut. CodeCarbon local facultatif ; coût/énergie inconnus = ND. |
| Retour arrière | Avant migration : sauvegarde et test de restauration ; conserver la version V1 et ses tests. En cas d'échec d'un moteur IA, désactiver son chemin et revenir au mode dégradé explicite avec revue humaine. RCS-94 doit encore démontrer la reprise. |

## Contrats et état des preuves

PR #16/19/12/20/14/23/31/30/34/29/33 intégrées. PR #18/#32/#53 restent distinctes et non fusionnées au contrôle. Voir docs/02_architecture_v1.md, docs/05_tp04_architecture_v2.md, docs/43_revue_pedagogique_tp08_architectures.md, docs/54_rcs_multiuser_architecture_value.md et docs/57_rcs_demo_api_and_operational_decisions.md. Le contrat SQL V1 n'est pas modifié.

Les preuves TP08 RCS-91–95 restent à produire. Le dossier d'architecture est un livrable de conception, pas une certification de production. Ce complément, préparé par la coordination en relais d'Ayoub, doit être relu indépendamment par un membre non auteur ; ne pas assimiler les approbations de la PR #24 à une validation du complément.

## Complément stockage multimodal et hébergement — 05/12

Voir [architecture des données hétérogènes](60_rcs43_multimodal_storage_hosting.md). PostgreSQL/JSONB pour métier et métadonnées, stockage objet privé pour médias autorisés, couches Bronze/Silver/Gold et Parquet ; TimescaleDB et pgvector conditionnels aux benchmarks. Pages pour démonstration, backend local privé pour preuves, Vercel/front et cloud privé candidats sans achat. Aucun déploiement cloud, aucune ingestion réelle de médias, aucune migration SQL revendiqués.
