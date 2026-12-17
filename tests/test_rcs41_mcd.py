"""RCS-41 — contrôle du livrable documentaire (sections attendues, statut des chiffres, pas de secret)."""
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs/25_rcs41_mcd.md"


def test_document_present_and_complete():
    text = DOC.read_text(encoding="utf-8")
    for needle in ['RG1', 'RG10', '(0,n)', '(1,1)', 'JMerise']:
        assert needle in text, needle


def test_jmerise_export_present_and_valid():
    """Le MCD JMerise (.mcd, sérialisation Java) et son export PNG sont versionnés et référencés."""
    root = Path(__file__).resolve().parents[1] / "docs" / "jmerise"
    mcd = (root / "RCS41_MCD_RoboCare.mcd").read_bytes()
    png = (root / "RCS41_MCD_RoboCare.png").read_bytes()
    assert mcd[:4] == b"\xac\xed\x00\x05"          # en-tête de sérialisation Java (format JMerise)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    for name in ("SOURCE_DONNEES", "EXPERIMENT_METRIC", "EVALUE", "DECIDE"):
        assert name.encode() in mcd, name
    assert b"commit_sha" in mcd                      # nom SQL canonique déjà aligné dans le binaire
    assert b"PASSER PAR" not in mcd                  # codes d'association du modèle d'exemple renommés
    text = DOC.read_text(encoding="utf-8")
    assert "jmerise/RCS41_MCD_RoboCare.png" in text and "MESURE_RUN  (1,1)" not in text


def test_no_secret_or_patient_identifier():
    text = DOC.read_text(encoding="utf-8").lower()
    for bad in ("api_key=", "sk-", "ghp_", "password="):
        assert bad not in text


def test_mermaid_cardinality_matches_rg10():
    """RG10 : 1..n métriques par run, donc `||--|{` et non `||--o{` (0..n)."""
    text = DOC.read_text(encoding="utf-8")
    assert "EXPERIMENT_RUN ||--|{ EXPERIMENT_METRIC" in text
    assert "EXPERIMENT_RUN ||--o{ EXPERIMENT_METRIC" not in text


def test_generated_mld_exports_present():
    root = Path(__file__).resolve().parents[1] / "docs" / "jmerise"
    assert (root / "RCS41_MLD_RoboCare.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    excerpt = root / "RCS41_MLD_RoboCare_jmerise_mysql_export_incomplet.txt"
    assert excerpt.exists()
    assert "activer cette version pour voir la suite" in excerpt.read_text(encoding="utf-8")
    assert not (root / "RCS41_MLD_RoboCare_jmerise_mysql.sql").exists()
