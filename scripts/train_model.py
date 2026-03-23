# Train a simple pipeline: feature extraction -> IsolationForest (anomaly) and RandomForest (supervised)
import json
from pathlib import Path
import pandas as pd
from backend.utils import extract_features_from_session
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.model_selection import train_test_split
import joblib

DATA = Path(__file__).resolve().parents[1] / "models" / "sample_sessions.jsonl"
OUT_DIR = Path(__file__).resolve().parents[1] / "models"
OUT_DIR.mkdir(parents=True, exist_ok=True)

rows = []
with open(DATA) as f:
    for line in f:
        obj = json.loads(line)
        label = 0 if obj['label']=='genuine' else 1
        features = extract_features_from_session(obj['session'])
        features['label'] = label
        rows.append(features)

df = pd.DataFrame(rows).fillna(-1)
X = df.drop(columns=['label'])
y = df['label']

X_train, X_test, y_train, y_test = train_test_split(X, y, stratify=y, test_size=0.25, random_state=42)
clf = RandomForestClassifier(n_estimators=100, class_weight='balanced', random_state=42)
clf.fit(X_train, y_train)
print("Supervised training done. Test accuracy:", clf.score(X_test, y_test))

iso = IsolationForest(n_estimators=200, contamination=0.15, random_state=42)
iso.fit(X[y==0])
print("IsolationForest trained on genuine only.")

joblib.dump(clf, OUT_DIR / "rf_model.joblib")
joblib.dump(iso, OUT_DIR / "iso_model.joblib")
df.to_csv(OUT_DIR / "features_dataset.csv", index=False)
print("Saved models and dataset to", OUT_DIR)
