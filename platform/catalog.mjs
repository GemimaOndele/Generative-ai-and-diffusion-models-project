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
  ],
  [
    "CAND-IMG",
    "MedEquip30 — Mendeley Data",
    "Image réelle d'équipements",
    "Référencé, non ingéré",
    "30 catégories médicales et premiers secours",
    "Licence et contenu à vérifier avant import",
    "https://data.mendeley.com/datasets/6skm7ngr8k/1"
  ],
  [
    "CAND-VIDEO",
    "IPAD — Industrial Process Anomaly Detection",
    "Vidéo réelle et synthétique",
    "Référencé, non ingéré",
    "16 dispositifs industriels, plus de 6 h",
    "Droits de redistribution à vérifier ; non médical",
    "https://ljf1113.github.io/IPAD_VAD/"
  ],
  [
    "CAND-LOG",
    "Loghub — HDFS (échantillon 2k)",
    "Logs techniques réels",
    "Échantillon public analysé ; agrégats vérifiés",
    "2 000 lignes · 1 920 INFO · 80 WARN",
    "Recherche académique, Zhu et al. (ISSRE 2023) ; non médical ; aucun message brut redistribué",
    "https://github.com/logpai/loghub/blob/master/HDFS/HDFS_2k.log"
  ],
  [
    "CAND-SEQ",
    "NASA C-MAPSS",
    "Séries séquentielles",
    "Référencé, non ingéré",
    "Cycles de dégradation simulés",
    "Source NASA ; moteur aéronautique, non médical",
    "https://data.nasa.gov/dataset/c-mapss-aircraft-engine-simulator-data"
  ],
  [
    "CAND-AUDIO",
    "MIMII — Hitachi",
    "Audio de machines",
    "Deux enregistrements acquis et vérifiés",
    "2 WAV × 10 s · mono PCM 16 kHz",
    "CC BY-SA 4.0 · Hitachi 2019, canal 1 du sous-ensemble WSU ; non médical",
    "https://zenodo.org/records/3384388"
  ],
  [
    "CAND-DEFECT",
    "MVTec AD",
    "Images de défauts",
    "Référencé, non ingéré",
    "Images d'inspection industrielle",
    "Conditions de recherche à vérifier ; non médical",
    "https://www.mvtec.com/research-teaching/datasets/mvtec-ad"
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

export const logEvidence=Object.freeze({source:"Loghub HDFS_2k.log",blob:"08f7fd73e8cc48ad3fa6a6a7ae97a726a6e66634",rows:2000,levels:{INFO:1920,WARN:80},rawPublished:false,scope:"system_log_research_non_medical",citation:"Zhu et al., Loghub: A Large Collection of System Log Datasets for AI-driven Log Analytics, ISSRE 2023"});
