"""Run with streamlit run src/rcs/ui/interventions_app.py --server.address 127.0.0.1."""
import os
from pathlib import Path
import sys
import streamlit as st

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from rcs.ui.intervention_history import history

st.set_page_config(page_title="RoboCare Sentinel — interventions", layout="wide")
st.title("Interventions et historique")
st.warning("SUBSTITUT INDUSTRIEL · NON MÉDICAL · LECTURE SEULE")
st.caption("Consultation des interventions AI4I liées à une alerte validée. Aucun ordre ni diagnostic.")
db = Path(os.environ.get("RCS_DB", ROOT / "data" / "rcs_poc.sqlite"))
status = st.selectbox("Statut", ["Tous", "ouverte", "en_cours", "cloturee"])
try:
    result = history(db, status=None if status == "Tous" else status)
except (OSError, ValueError):
    st.info("Base POC indisponible ou paramètres invalides.")
    st.stop()
except Exception:
    st.error("Schéma POC indisponible ou incompatible.")
    st.stop()
st.caption(result["limitations"])
if not result["rows"]:
    st.info("Aucune intervention liée disponible pour ce filtre (ND, pas une preuve d'absence de panne).")
else:
    st.dataframe(result["rows"], use_container_width=True)
