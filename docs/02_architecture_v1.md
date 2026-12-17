# RoboCare Sentinel — Architecture v1 (`RCS-43`)

> **Status**: Consolidation documentaire au 17/12/2026 — état déployé et cible distingués. Le schéma initial ci-dessous est conservé comme historique.  
> **Domain**: Predictive maintenance & anomaly triage for **biomedical equipment (multi-family scope; pilot family pending RCS-19 / DEC-02)** (decision-support only; human-in-the-loop mandatory, zero autonomous actuation on medical devices).

---

## 0. Architecture de référence — état vérifié au 17/12/2026

L'application de démonstration consolidée intègre la refonte UX/UI d'Omar (PR #86)
sur `dev/governance-integration` (PR #53 vers `main`). Le service Render est
déployé sur le commit `a06b96f`; les migrations PostgreSQL v8.1/v9/v10 ont été
réalisées sur Neon. Cela ne démontre ni une qualification clinique, ni le
déploiement Azure, ni une recette exhaustive de tous les modèles IA.

```mermaid
flowchart LR
    People["9 profils métier de démonstration"] -->|HTTPS| Render
    Proto["GitHub Pages — prototype statique distinct"]
    People -.-> Proto
    subgraph Current["Préproduction actuelle"]
      Render["Render : interface métier + API Python"]
      Auth["Sessions et contrôle des accès serveur"]
      Lia["Lia : texte, voix/vision conditionnelles"]
      Neon[("Neon PostgreSQL : migrations v8.1/v9/v10")]
      Render --> Auth
      Render --> Lia
      Auth --> Neon
      Render --> Neon
    end
    Dataset["AI4I : proxy industriel non médical"] --> Experiments["Expériences versionnées : ML, diffusion, Multi-LLM"]
    Experiments -.->|intégration IA à vérifier| Render
    Git["GitHub : branche d'intégration, PR #53 vers main"] --> Render
    subgraph Target["Cible Azure — non attestée en production"]
      ACA["Azure Container Apps ou calcul adapté aux modèles / quotas"]
      Store["Stockage privé et artefacts modèles"]
      Obs["Supervision, alertes, budgets"]
      ACA --> Store
      ACA --> Obs
    end
    Git -.->|CI/CD depuis main après fusion et validation| ACA
    ACA -.->|connexion Neon ou migration DB ratifiée| Neon
```

| Couche | Décision et état | Limite / preuve attendue |
|---|---|---|
| Application | Render, refonte #86; prototype GitHub Pages distinct | Recette distante des neuf profils sur le SHA déployé, sans confondre CI et parcours humain. |
| Persistance | PostgreSQL Neon, migrations additives v8.1/v9/v10 | Sauvegarde/restauration documentées; POC PostgreSQL V2 distinct, non adopté comme remplacement. |
| Monitoring | Quatre dimensions : parc, mesures/anomalies, alertes et traçabilité/coûts | Données de démonstration et proxy AI4I; aucun flux hospitalier réel attesté. |
| IA | Expériences ML/diffusion/Multi-LLM versionnées; Lia intégrée au socle | Vérifier les modèles réellement chargés, les modalités voix/vision, les latences et le fallback; test de démarrage CPU insuffisant pour prouver les performances. |
| Sécurité | Contrôle d'accès serveur, validation humaine des recommandations; aucune commande autonome aux machines | Pas de données patient réelles; tests métier, sécurité et éthique à compléter. |
| Cloud cible | Azure piloté par Ayoub : calcul, stockage privé, supervision, déploiement depuis main | Quotas, crédits, ressources effectives, URL, smoke tests, RTO et coût à prouver (RCS-91/92/93/94). Pas d'achat ni migration implicite. |

**Références :** PR #53 et #86; procédure de migration et rollback dans `docs/100`;
décision de déploiement et ratification RCS-91; synthèse scientifique RCS-85
(`docs/49_rcs85_synthese_tp05.md`). La branche `main` est la cible unique de
publication après les contrôles et la fusion, non un espace de développement libre.
La bascule Azure nécessite une validation de disponibilité, d'intégrité et de
performance; Render + Neon demeure le repli de démonstration tant qu'elle n'est
pas démontrée.

---

**Historique — architecture logique initiale v1.** Les sections suivantes
préservent les décisions de conception, les chemins et les références PR de
l'époque ; leurs mentions de branches ouvertes et de SQLite ne décrivent pas
l'état de préproduction actuel.

## 1. Architectural Goals & Safety Boundaries

1. **Deterministic Ingestion & Deduplication**: Telemetry and maintenance CSV/JSON batches are validated against `data/contracts/ai4i_v1.json`, hashed (`SHA-256`) for idempotency in `src/rcs/ingestion.py`, quarantined on schema errors, and deduplicated before alert creation.
2. **4-View Monitoring & Anomalies Frontend**: Biomedical engineers monitor equipment fleet health, anomaly scores, alert queues, and audit/cost traces via `frontend/monitoring/` (4-view dashboard) and the Streamlit anomalies view (`RCS-52`).
3. **Diffusion + Multi-LLM Bounded Orchestrator**:
   - **Diffusion / Baseline Anomaly Engine (J1)**: Compares rule/ML baselines against the temporal diffusion PoC (`experiments/rcs69_*.py`) to score anomalies on synthetic signals or the non-medical industrial proxy; no demonstrated clinical drift detection.
   - **Multi-LLM Bounded Orchestrator (J2)**: Routes anomaly triage and maintenance recommendations in `src/orchestrator.py` under strict token, latency, and cost budgets, with citation checks and deterministic fallback to human review.
4. **Local CodeCarbon Observability**: Estimates local compute energy (kWh) and estimated CO2e in `src/observability/codecarbon_local.py` alongside latency and EUR cost per successful task (FinOps & Green AI).
5. **Human-in-the-Loop (HITL) Guarantee**: All alerts in `src/rcs/alerts.py` require biomedical engineer validation (`a_qualifier` → `validee` / `rejetee`). The system never sends commands to physical medical equipment.

---

## 2. System Architecture Diagram

```mermaid
flowchart LR
    subgraph Sources["Telemetry & Reference Sources"]
        S1["AI4I industrial synthetic proxy — NON-medical"]
        S2["Device Metadata (AccessGUDID)"]
        CONTRACT["Data Contract: data/contracts/ai4i_v1.json (PR #16)"]
    end

    subgraph Backend["Deterministic Ingestion & Alert Pipeline"]
        ING["src/rcs/ingestion.py — Validation, Quarantine & SHA-256 Idempotency (PR #12)"]
        ALERTS["src/rcs/alerts.py — Alert Deduplication & HITL Validation (PR #20)"]
        API["Local Backend API Layer (PR #31 / #32)"]
    end

    subgraph Persistence["DB Persistence (SQLite POC -> PostgreSQL)"]
        DB["sql/001_init_schema.sql & src/rcs/db.py (PR #19 / #20)"]
    end

    subgraph AI["AI Engines (Diffusion + Multi-LLM)"]
        DIFF["experiments/rcs69_*.py — Diffusion PoC & ML Baselines (PR #7)"]
        ORCH["src/orchestrator.py — Bounded Multi-LLM Orchestrator"]
        FALLBACK["Deterministic Fallback & Human Escalation"]
    end

    subgraph Obs["Local Observability (FinOps & Green AI)"]
        CC["src/observability/codecarbon_local.py — kWh & CO2e Tracker (PR #3)"]
    end

    subgraph Frontend["Frontend — Monitoring & Anomaly Views"]
        UI_DASH["frontend/monitoring/ — 4-View Dashboard (PR #31 / #32)"]
        UI_ST["Streamlit Anomalies View — RCS-52 (PR #14)"]
    end

    S1 --> ING
    S2 -.->|Reference metadata only; future separate adapter| ING
    CONTRACT -.-> ING

    ING -->|Validated & Idempotent Batches| DB
    ING -->|Sensor Windows| DIFF
    DIFF -->|Anomaly Scores| ALERTS
    ALERTS -->|Deduplicated Alerts & HITL State| DB

    DB --> ORCH
    ORCH -->|Budget / Policy Breach| FALLBACK
    ORCH -->|Grounded Triage Draft| DB
    FALLBACK --> DB

    DIFF -.-> CC
    ORCH -.-> CC
    CC -->|Energy & Cost Traces| DB

    DB -.->|Target integration, not current demo| API
    API --> UI_DASH
    DB --> UI_ST
    UI_DASH -->|Engineer HITL Decision| API
    API -.->|Target integration; demo uses separate fictional SQLite| ALERTS
```

---

## 3. Component-to-Repository Mapping

| Layer | Component | Repository Path(s) | Open PR(s) / Ticket | Responsibility |
| :--- | :--- | :--- | :--- | :--- |
| **Frontend** | 4-View Monitoring Dashboard | `frontend/monitoring/` (`index.html`, `app.js`, `ai4i_preview.*`, `demo.json`, `style.css`) | PR #31, PR #32 (`RCS-38`) | Fleet overview, measurements/anomalies, alert triage, and observability views. |
| **Frontend** | Streamlit Anomalies View | Streamlit view & `scripts/demo_pipeline.py` | PR #14 (`RCS-52`) | Interactive inspection of measurements, anomaly scores, and source traceability. |
| **Data Contract** | Versioned JSON Contract | `data/contracts/ai4i_v1.json` | PR #16 (`RCS-40`) | Formal schema, types, bounds, and provenance rules for incoming batches. |
| **DB Persistence** | Schema & Data Access | `sql/001_init_schema.sql`, `src/rcs/db.py` | PR #19 (`RCS-42`), PR #20 (`RCS-50`) | Relational schema (`PK`/`FK`/`CHECK`/`UNIQUE`) and SQLite POC persistence for measurements, alerts, and audit logs. |
| **Ingestion** | Deterministic CSV Ingestion | `src/rcs/ingestion.py` | PR #12 (`RCS-49`) | Contract validation, invalid-row quarantine, `SHA-256` idempotency, and import manifests. |
| **Alerts & HITL** | Alert Deduplication & Review | `src/rcs/alerts.py` | PR #20 (`RCS-50`) | Deduplicated alert lifecycle and mandatory human-in-the-loop sign-off with audit trail. |
| **AI — J1** | Diffusion PoC & Baselines | `experiments/rcs69_*.py` | PR #7 (`RCS-69`) | Synthetic DDPM reconstruction/generation PoC and baseline anomaly comparison. |
| **AI — J2** | Multi-LLM Orchestrator | `src/orchestrator.py` | PR #30 (`RCS-75`), #34 (`RCS-61`) | Bounded routing/cascade orchestrator with token/cost/latency guards and fallback. |
| **Observability** | Local CodeCarbon Tracker | `src/observability/codecarbon_local.py` | PR #3 (`RCS-81`) | Local energy (kWh) and CO2e tracking for FinOps and Green AI reporting. |

---

## 4. Integration & Merge Order

PR #1 is merged. The paths below exist on feature branches or are target interfaces, not a deployed integrated system. Do not merge overlapping files independently.

1. Review data contract #16 and canonical SQL #19; align #12 (ingestion), #20 (storage/HITL), #14 (Streamlit) and #23 (cross-integration) with that schema. Verify the complete pipeline after integration.
2. Review #30 before #34; #29 before #33; #31 before #32. Retarget dependent PRs to main after the parent integration and rerun CI.
3. PRs #8 and #22 are superseded by #31 and #32 respectively; do not merge duplicate implementations.
4. #3 and #7 require their own reviews and scientific evidence. The four-view prototype uses fictional fixtures and its own local SQLite; #32 is read-only AI4I export, not live biomedical control.

## 5. Storage architecture decision (proposed)

- Relational SQL supports transactional integrity for observation, alert, human decision, intervention and audit (FK, CHECK, UNIQUE).
- SQLite is appropriate for the local single-user POC and the approximately 10,000-row AI4I proxy; reproducible without a server. No production authentication is claimed.
- A warehouse or medallion infrastructure is disproportionate at this stage. The logical layers are raw data/hash (bronze), validated observations/quarantine (silver), analyses and alerts (gold), without claiming a deployed lakehouse.
- PostgreSQL is a candidate when concurrent users, access controls, backup and operations require it; migration and security review are prerequisites.
- AI4I is a synthetic industrial non-medical dataset; no biomedical telemetry or pilot family is approved by this architecture. CodeCarbon estimates local energy only; remote energy remains ND. The diagram shows target links, not all currently implemented integrations.
