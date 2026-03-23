# Simple evaluation script printing confusion matrix & sample predictions
import joblib, pandas as pd
from pathlib import Path
from sklearn.metrics import confusion_matrix, classification_report

OUT_DIR = Path(__file__).resolve().parents[1] / "models"
clf = joblib.load(OUT_DIR / "rf_model.joblib")
df = pd.read_csv(OUT_DIR / "features_dataset.csv")
X = df.drop(columns=['label'])
y = df['label']
pred = clf.predict(X)
print(classification_report(y, pred))
print("Confusion matrix:\n", confusion_matrix(y, pred))
