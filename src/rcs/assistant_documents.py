"""Small, curated documentation retrieval index for the preview.

Extractive answers are bounded to curated project design text, never to
unverified vendor procedures or user uploads. This is a lexical retrieval
baseline for future RAG, not a medical model or trained vector index.
"""
import re
import unicodedata

DOCS = (
    {"id":"fleet-scenarios","source":"docs/83_rcs_aligned_fleet_scenarios.md","section":"Banque de scénarios alignés",
     "aliases":("scenarios multimodaux","banque de scenarios","modalites du parc","donnees synthetiques du parc"),
     "fr":"Le laboratoire du parc associe sept modalités à chaque scénario synthétique. Les variantes entraînement et test sont séparées et les classifieurs spécialisés fusionnent leurs prédictions avec abstention. Les résultats ne sont pas des diagnostics médicaux.",
     "en":"The fleet lab aligns seven modalities per synthetic scenario. Training and test variants are separate; specialized classifiers fuse their predictions with abstention. Results are not medical diagnoses."},
    {"id":"data-quality","source":"docs/60_rcs43_multimodal_storage_hosting.md","section":"Cible hybride minimale",
     "aliases":("politique de donnees","controle des donnees","qualite des donnees","bronze silver gold","donnees manquantes","signification du gris","que signifie le gris"),
     "fr":"Les données autorisées sont contrôlées avant exploitation : provenance, format, doublons, fraîcheur et valeurs absentes. Une donnée absente ne signifie jamais un état normal. Les entrées invalides restent en quarantaine.",
     "en":"Authorized data are checked for provenance, format, duplicates, freshness and missing values. Missing data never imply normal operation. Invalid inputs are quarantined."},
    {"id":"storage","source":"docs/60_rcs43_multimodal_storage_hosting.md","section":"Choix et alternatives à benchmarker",
     "aliases":("architecture de stockage","stockage hybride","base de donnees hybride","stockage des medias","stockage durable"),
     "fr":"La cible prévoit PostgreSQL/JSONB pour les transactions et métadonnées, un stockage objet privé pour les médias et Parquet pour les données dérivées. TimescaleDB et pgvector restent conditionnés aux benchmarks. Le stockage distant permanent n'est pas encore validé.",
     "en":"The target uses PostgreSQL/JSONB for transactions and metadata, private object storage for media and Parquet for derived data. TimescaleDB and pgvector are conditional on benchmarks. Permanent remote storage is not yet validated."},
    {"id":"forecast","source":"docs/59_rcs43_architecture_as_built_target.md","section":"Décisions et frontières",
     "aliases":("prediction de panne","probabilite de panne","prevision reelle","predire une panne","risque futur","horizon de prediction"),
     "fr":"Le projet distingue une projection de démonstration d'une prévision de panne validée. Les modèles doivent s'abstenir si les données sont absentes ou invalides. Aucun seuil de simulation ne vaut seuil fabricant ; la revue humaine reste indispensable.",
     "en":"The project distinguishes demonstration projections from validated failure forecasts. Models must abstain when data are missing or invalid. Simulation thresholds are not manufacturer thresholds; human review remains essential."},
    {"id":"latency","source":"docs/60_rcs43_multimodal_storage_hosting.md","section":"Hébergement",
     "aliases":("latence prioritaire","delai de notification","latence de bout en bout","mesurer la latence","alerte independante du llm"),
     "fr":"Le chemin d'alerte prioritaire doit être indépendant du LLM. Les délais capture-ingestion, traitement-alerte et notification sont à mesurer séparément. L'assistant documentaire peut fonctionner en mode dégradé ; aucun SLA clinique n'est établi.",
     "en":"The priority alert path must be independent of the LLM. Capture-to-ingestion, processing-to-alert and notification delays must be measured separately. The document assistant may operate in a degraded mode; no clinical SLA has been established."},
)

def retrieve(question, language="fr"):
    if not isinstance(question,str) or len(question)>600:
        return None
    normalized=" ".join("".join(c for c in unicodedata.normalize("NFKD",question.casefold()) if not unicodedata.combining(c)).split())
    # Only explicit questions about project design; do not capture device repair
    # instructions or prediction requests for a particular machine.
    if not re.match(r"^(?:quelle?s? |quels? |quel |que |comment |pourquoi |explique |peux-tu expliquer |what |how |why )",normalized):
        return None
    if re.search(r"\b(?:reparer|regler|arreter|debrancher|patient|repair|adjust|disconnect)\b",normalized):
        return None
    if not any(term in normalized for term in ("projet","application","plateforme","robocare","du gris","donnees manquantes","architecture de stockage","stockage hybride","latence de bout en bout")):
        return None
    for doc in DOCS:
        if any(alias in normalized for alias in doc["aliases"]):
            return {"text":doc["en" if language=="en" else "fr"],
                    "sources":[{"document":doc["source"],"section":doc["section"]}],
                    "scope":"project_documentation_only","method":"curated_lexical_retrieval"}
    return None
