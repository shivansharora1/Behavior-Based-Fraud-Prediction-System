import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.header("📊 Dataset Overview")


MODEL_DIR = Path(__file__).resolve().parents[2] / "models"
DATA_FILE = MODEL_DIR / "features_dataset.csv"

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

data = load_data()

if data.empty:
    st.warning("No dataset found. Please run `scripts/train_model.py` to generate features_dataset.csv.")
else:
    st.subheader("Feature Dataset Summary")
    st.dataframe(data.head())

    st.markdown("### Label Distribution")
    fig = px.histogram(data, x="label", title="Genuine (0) vs Fraud (1)")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Feature Correlation Heatmap")
    corr = data.corr(numeric_only=True)
    fig_corr = px.imshow(corr, text_auto=True, title="Feature Correlation Heatmap")
    st.plotly_chart(fig_corr, use_container_width=True)
