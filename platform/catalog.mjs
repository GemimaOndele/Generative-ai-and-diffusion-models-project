// Public aggregate evidence only; no raw dataset or clinical telemetry.
export const importEvidence=Object.freeze({
  "source": {
    "id": "S04",
    "nom": "AI4I 2020 Predictive Maintenance Dataset (UCI)",
    "url": "https://archive.ics.uci.edu/dataset/601/ai4i",
    "licence": "CC BY 4.0",
    "categorie": "Substitut générique NON médical (données synthétiques industrielles)",
    "date_verif": "2026-11-20"
  },
  "import": {
    "fichier": "ai4i2020.csv",
    "sha256": "dc6630cd9b1f0f853922fad78a1b6436570d3f1ec863f1dd5c4340ac56bc8a8e",
    "statut": "importe",
    "lot_id": 1,
    "nb_lignes": 10000,
    "nb_acceptees": 10000,
    "nb_rejetees": 0,
    "nb_doublons": 0,
    "erreurs": []
  },
  "genere_le": "2026-11-20T12:09:53+00:00"
});
export const sourceCatalog=Object.freeze([
  [
    "S04",
    "AI4I 2020 — UCI",
    "Tabulaire",
    "Import vérifié",
    "10 000 lignes · 339 labels de panne",
    "CC BY 4.0 · données synthétiques industrielles",
    "https://archive.ics.uci.edu/dataset/601/ai4i"
  ],
  [
    "S05",
    "MIMII DUE — Hitachi",
    "Audio industriel",
    "Référencé, non ingéré",
    "Environ 9,4 Go selon la fiche RCS-25",
    "CC BY-NC-SA 4.0 à vérifier avant acquisition",
    "https://zenodo.org/records/4740355"
  ],
  [
    "S01",
    "openFDA MAUDE",
    "Signalements documentaires",
    "Référencé, ingestion non attestée",
    "ND",
    "Droits et contenu à auditer",
    "https://open.fda.gov/apis/device/event/"
  ],
  [
    "S02",
    "openFDA Recalls",
    "Rappels documentaires",
    "Référencé, ingestion non attestée",
    "ND",
    "Droits et contenu à auditer",
    "https://open.fda.gov/apis/device/recall/"
  ],
  [
    "S03",
    "AccessGUDID",
    "Métadonnées équipements",
    "Référencé, ingestion non attestée",
    "ND",
    "Pas une télémétrie de machine",
    "https://accessgudid.nlm.nih.gov/"
  ],
  [
    "J2",
    "Corpus documentaire du projet",
    "Texte",
    "Corpus versionné, gel à valider",
    "8 documents candidats selon contrat RCS-40",
    "Original pédagogique, pas de données patient",
    ""
  ],
  [
    "J1",
    "Fixtures diffusion du projet",
    "Séries artificielles",
    "Rejeux historiques exécutés",
    "20 et 250 mises à jour",
    "Original pédagogique",
    ""
  ]
]);
export const roleDescriptions=Object.freeze({
  "it_admin": "Gère les comptes, les sessions et la configuration ; ne valide ni dépenses ni interventions.",
  "biomedical_manager": "Supervise le parc, qualifie les priorités, valide techniquement les dossiers et propose les remplacements.",
  "biomedical_technician": "Analyse les signaux et la qualité des données, qualifie les incidents et consigne les interventions.",
  "clinical_staff": "Médecin : consulte les équipements et signale les incidents au service biomédical.",
  "operator": "Manipulateur : consulte son parc et signale les anomalies observées.",
  "midwife": "Sage-femme : consulte les équipements de son périmètre et transmet les incidents.",
  "finance": "Contrôle les enveloppes et valide les propositions financières.",
  "procurement": "Gère les demandes de devis et le suivi des achats après validation.",
  "supplier": "Répond uniquement aux demandes de devis attribuées."
});
