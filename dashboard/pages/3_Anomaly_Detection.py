import streamlit as st
import pandas as pd
import joblib
import numpy as np
import plotly.express as px
from pathlib import Path

st.header("📈 Anomaly Detection (Isolation Forest)")

MODEL_DIR = Path(__file__).resolve().parents[2] / "models"
DATA_FILE = MODEL_DIR / "features_dataset.csv"
ISO_MODEL = MODEL_DIR / "iso_model.joblib"
from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parents[1]   # points to project root /dashboard
DB_PATH = BASE_DIR / "models" / "behaviour_auth.db"

def read_sql(query: str) -> list[tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query)
    rows = cur.fetchall()
    conn.close()
    return rows

# Example:
# users = read_sql("SELECT username, created_at FROM users")


@st.cache_data
def load_data():
    if DATA_FILE.exists():
        return pd.read_csv(DATA_FILE)
    else:
        return pd.DataFrame()

@st.cache_resource
def load_model():
    if ISO_MODEL.exists():
        return joblib.load(ISO_MODEL)
    return None

data = load_data()
iso_model = load_model()

if iso_model is None:
    st.error("Isolation Forest model not found. Please run `scripts/train_model.py`.")
elif data.empty:
    st.warning("Dataset missing. Please train and generate dataset first.")
else:
    st.markdown("The chart below shows a random subset of sessions with anomaly scores:")

    subset = data.sample(min(100, len(data)))
    preds = iso_model.predict(subset.drop(columns=["label"]))
    subset["anomaly"] = np.where(preds == -1, "Fraud-Like", "Normal")

    fig = px.scatter(
        subset,
        x="iki_mean",
        y="mouse_move_mean_step",
        color="anomaly",
        size="num_keystrokes",
        hover_data=["label", "paste_count"],
        title="Anomaly Detection Visualization"
    )
    st.plotly_chart(fig, use_container_width=True)
