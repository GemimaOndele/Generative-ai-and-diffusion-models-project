"""RCS-54: read-only projection of the industrial AI4I POC intervention history.

Only synthetic/non-medical S04 records and AI4I-* equipment. No free-text,
pseudonyms, audit actors or patient data are exported. No write operation.
"""
from pathlib import Path
import sqlite3
from contextlib import closing
from rcs.ingestion import SOURCE_AI4I


def history(db_path, equipment=None, status=None, limit=100):
    if type(limit) is not int or not 1 <= limit <= 500:
        raise ValueError("limit must be an integer in 1..500")
    if equipment is not None and (not isinstance(equipment, str)
                                  or not equipment.startswith("AI4I-")
                                  or len(equipment) > 80):
        raise ValueError("industrial AI4I equipment only")
    if status is not None and status not in {"ouverte", "en_cours", "cloturee"}:
        raise ValueError("invalid intervention status")
    path = Path(db_path).resolve()
    if not path.is_file():
        raise FileNotFoundError("POC database not found")
    query = """
    SELECT i.id AS intervention_id, i.equipement_id, i.statut AS intervention_status,
           i.cree_le AS created_at, a.id AS alert_id, a.statut AS alert_status,
           a.gravite AS alert_severity, a.decide_le AS decision_at,
           u.role AS responsible_role, m.model_version, l.sha256 AS source_sha256,
           s.id AS source_id,
           (SELECT max(au.horodatage) FROM audit au
             WHERE au.cible='intervention:' || i.id
               AND au.evenement='intervention_ouverte') AS opening_audit_at
      FROM intervention i
      JOIN equipement e ON e.id=i.equipement_id
      JOIN alerte a ON a.id=i.alerte_id AND a.equipement_id=i.equipement_id
      JOIN analyse_modele m ON m.id=a.analyse_id
      JOIN observation o ON o.id=m.observation_id AND o.equipement_id=e.id
      JOIN lot_import l ON l.id=o.lot_id
      JOIN source_donnees s ON s.id=l.source_id
      JOIN utilisateur u ON u.id=i.responsable_id
     WHERE e.est_fictif=1 AND e.id GLOB 'AI4I-*' AND s.id='S04'
       AND s.categorie=? AND s.url=? AND s.licence=?
       AND a.statut='validee' AND u.role IN ('technicien','responsable')
       AND (? IS NULL OR e.id=?) AND (? IS NULL OR i.statut=?)
     ORDER BY i.cree_le DESC, i.id DESC LIMIT ?
    """
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA query_only=ON")
        rows = [dict(r) for r in db.execute(query, (SOURCE_AI4I['categorie'], SOURCE_AI4I['url'], SOURCE_AI4I['licence'], equipment, equipment, status, status, limit))]
    return {"source_mode": "industrial_proxy_non_medical", "medical_data": False,
            "clinical_use": False, "read_only": True, "control_enabled": False,
            "actions": [], "rows": rows,
            "limitations": "Approved linked AI4I interventions only; manual/unlinked or non-S04 records not displayed. No medical inference."}
