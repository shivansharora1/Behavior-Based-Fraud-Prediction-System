import streamlit as st
import pandas as pd
import joblib
from pathlib import Path

st.header("🎯 Model Testing — Fraud Probability Simulation")

MODEL_DIR = Path(__file__).resolve().parents[2] / "models"
RF_MODEL = MODEL_DIR / "rf_model.joblib"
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

@st.cache_resource
def load_model():
    if RF_MODEL.exists():
        return joblib.load(RF_MODEL)
    return None

rf_model = load_model()

if rf_model is None:
    st.error("Model not found. Please train it first using `scripts/train_model.py`.")
else:
    st.markdown("Use sliders to simulate a user's behaviour and get fraud probability:")

    num_keystrokes = st.slider("Number of Keystrokes", 0, 200, 80)
    paste_count = st.slider("Paste Count", 0, 5, 0)
    mouse_move_mean = st.slider("Mouse Move Mean Step", 0.0, 30.0, 5.0)
    mouse_move_std = st.slider("Mouse Move Std Step", 0.0, 30.0, 2.0)
    session_duration = st.slider("Session Duration (s)", 0.0, 100.0, 20.0)
    iki_mean = st.slider("Inter-Key Interval Mean", 0.0, 1.0, 0.15)
    iki_std = st.slider("Inter-Key Std", 0.0, 1.0, 0.05)

    if st.button("Predict Fraud Probability"):
        x = pd.DataFrame([{
            "num_keystrokes": num_keystrokes,
            "num_mousemoves": 50,
            "num_clicks": 5,
            "iki_mean": iki_mean,
            "iki_std": iki_std,
            "iki_median": iki_mean,
            "paste_count": paste_count,
            "mouse_move_mean_step": mouse_move_mean,
            "mouse_move_std_step": mouse_move_std,
            "session_duration": session_duration
        }])
        prob = rf_model.predict_proba(x)[0][1]
        pred = rf_model.predict(x)[0]

        st.metric("Predicted Label", "Fraud" if pred == 1 else "Genuine")
        st.metric("Fraud Probability", f"{prob*100:.2f}%")

        if pred == 1:
            st.error("⚠️ Impersonation likely detected! OTP verification required.")
        else:
            st.success("✅ Behaviour matches profile — login safe.")
