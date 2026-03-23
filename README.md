# Behaviour-Based Fraud Detection — Prototype Project

This is a prototype for "Behaviour Based Fraud Detection for Impersonated Registrations".
It includes:
- frontend/ — demo page that captures keystroke & mouse events (JS) and posts them to backend
- backend/ — FastAPI ingestion endpoint and utilities for feature extraction
- scripts/ — synthetic data generation, train & evaluate scripts
- Dockerfile, requirements.txt

This prototype implements:
- Keystroke & mouse capture (features: inter-key intervals, paste counts, mouse step stats, session duration)
- Synthetic dataset generator with labeled "genuine" & "fraud" sessions
- Models: IsolationForest (anomaly detection) trained on genuine sessions; RandomForest (supervised)
- Simple evaluation pipeline

References: Your project brief and supporting research documents. :contentReference[oaicite:2]{index=2} :contentReference[oaicite:3]{index=3}

Quick start:
1. Create virtualenv and install:
