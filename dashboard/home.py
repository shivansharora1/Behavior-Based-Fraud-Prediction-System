# dashboard/Home.py
import streamlit as st
import pandas as pd
import plotly.express as px
import sqlite3
import json
from pathlib import Path
from datetime import datetime

# ------------------- SETTINGS -------------------
st.set_page_config(page_title="Behaviour-Based Fraud Detection Dashboard", layout="wide")

# Paths
BASE_DIR = Path(__file__).resolve().parents[1]
MODEL_DIR = BASE_DIR / "models"
DB_PATH = MODEL_DIR / "behaviour_auth.db"
DATA_FILE = MODEL_DIR / "features_dataset.csv"

# Title bar
st.markdown("<h1 style='text-align:center;'>🧭 Behaviour-Based Fraud Detection System</h1>", unsafe_allow_html=True)
st.markdown("<h4 style='text-align:center; color:gray;'>Impersonation Detection using Behavioural Biometrics</h4>", unsafe_allow_html=True)
st.divider()

# ------------------- TABS -------------------
tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Overview & Architecture", 
    "📁 Dataset & Model Insights", 
    "👤 User Behaviour Explorer",
    "🚨 Fraud & OTP Analytics"
])

# ------------------- TAB 1: Overview -------------------
with tab1:
    col1, col2 = st.columns([2, 1])
    with col1:
        st.subheader("System Overview")
        st.markdown("""
        This project demonstrates **Behaviour-Based Fraud Detection for Impersonated Registrations**  
        using keystroke dynamics, mouse movement, and typing rhythm to authenticate users seamlessly.
        """)

        st.markdown("""
        **Key Modules:**
        - 🖱️ Frontend (JS) captures user keystroke and mouse data during registration/login.  
        - ⚙️ FastAPI backend extracts behavioural features and stores them in SQLite.  
        - 🤖 ML Models (Random Forest, Isolation Forest) predict impersonation probability.  
        - 🔐 OTP verification triggers only for suspicious behaviour — ensuring both security & user convenience.
        """)

        st.info("This dashboard lets you visualize, analyze, and test behavioural patterns of genuine and impersonated logins.")

    with col2:
        st.image("https://i.imgur.com/vZKZAAU.png", caption="System Flow: Registration → Feature Extraction → Model → Decision")

    st.markdown("### 💡 Tech Stack")
    st.write("""
    - **Frontend:** HTML, JavaScript  
    - **Backend:** FastAPI, SQLite (SQLAlchemy ORM)  
    - **ML Models:** scikit-learn (Random Forest, Isolation Forest)  
    - **Dashboard:** Streamlit, Plotly  
    """)

# ------------------- TAB 2: Dataset & Model -------------------
with tab2:
    st.subheader("📁 Dataset Overview")
    if not DATA_FILE.exists():
        st.warning("No dataset found. Run `scripts/train_model.py` to generate features_dataset.csv.")
    else:
        df = pd.read_csv(DATA_FILE)
        st.dataframe(df.head(), use_container_width=True)

        col1, col2 = st.columns(2)
        with col1:
            fig = px.histogram(df, x="label", title="Label Distribution (0 = Genuine, 1 = Fraud)")
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            corr = df.corr(numeric_only=True)
            fig_corr = px.imshow(corr, text_auto=True, title="Feature Correlation Heatmap")
            st.plotly_chart(fig_corr, use_container_width=True)

    st.markdown("### 🔍 Model Insights")
    st.markdown("""
    The Random Forest model classifies sessions as **Genuine or Fraud**.  
    The Isolation Forest model identifies **outlier sessions** based on behavioural deviations.
    """)

# ------------------- TAB 3: User Behaviour Explorer -------------------
with tab3:
    st.subheader("👤 User Behaviour Explorer")
    if not DB_PATH.exists():
        st.error("Database not found. Please register/login at least once in the system to create `behaviour_auth.db`.")
    else:
        conn = sqlite3.connect(DB_PATH)
        users = pd.read_sql_query("SELECT username, created_at FROM users", conn)
        otps = pd.read_sql_query("SELECT username, code, expires_at, used FROM otps", conn)
        conn.close()

        if users.empty:
            st.warning("No users registered yet.")
        else:
            selected_user = st.selectbox("Select a user to view behavioural profile:", users["username"].tolist())

            conn = sqlite3.connect(DB_PATH)
            user_df = pd.read_sql_query(f"SELECT * FROM users WHERE username='{selected_user}'", conn)
            conn.close()

            st.markdown(f"### 👤 Behavioural Profile for `{selected_user}`")
            features_json = user_df["features_json"].iloc[0]
            if features_json:
                feats = json.loads(features_json)
                feat_df = pd.DataFrame(feats.items(), columns=["Feature", "Value"])
                st.dataframe(feat_df, use_container_width=True)

                st.markdown("### Visual Summary")
                fig = px.bar(feat_df, x="Feature", y="Value", title=f"Feature Distribution for {selected_user}")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No behavioural data available for this user yet.")

# ------------------- TAB 4: Fraud & OTP Analytics -------------------
with tab4:
    st.subheader("🚨 Fraud & OTP Activity")

    if not DB_PATH.exists():
        st.error("Database not found. Please run the backend and generate login activity first.")
    else:
        conn = sqlite3.connect(DB_PATH)
        otps = pd.read_sql_query("SELECT * FROM otps", conn)
        conn.close()

        if otps.empty:
            st.info("No OTP activity yet.")
        else:
            otps["used_str"] = otps["used"].apply(lambda x: "Used" if x else "Pending")
            st.dataframe(otps[["username", "code", "expires_at", "used_str"]], use_container_width=True)

            st.markdown("### OTP Usage Breakdown")
            fig = px.pie(otps, names="used_str", title="OTP Status Distribution")
            st.plotly_chart(fig, use_container_width=True)

            st.markdown("### OTPs by User")
            otp_counts = otps["username"].value_counts().reset_index()
            otp_counts.columns = ["username", "otp_requests"]
            fig2 = px.bar(otp_counts, x="username", y="otp_requests", title="Number of OTP Requests per User")
            st.plotly_chart(fig2, use_container_width=True)

st.divider()
st.markdown("<h5 style='text-align:center; color:gray;'>© 2025 Behaviour-Based Fraud Detection Project | Shivansh Arora</h5>", unsafe_allow_html=True)
