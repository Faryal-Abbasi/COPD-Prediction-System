# scripts/check_best_checkpoint.py
from pathlib import Path
import numpy as np
import joblib
from tensorflow.keras.models import load_model
from sklearn.metrics import accuracy_score, classification_report

PROJECT_ROOT = Path(r"D:\BS Computer Science\FYP\COPD-DBN")
MODELS_DIR = PROJECT_ROOT / "models"
FEATURES_DIR = PROJECT_ROOT / "features"

# Load model and scaler
model = load_model(MODELS_DIR / "dbn_best.h5")
scaler = joblib.load(MODELS_DIR / "scaler.save")

# Load validation data
X_val = np.load(FEATURES_DIR / "X_val.npy")
y_val = np.load(FEATURES_DIR / "y_val.npy")

X_val_s = scaler.transform(X_val)
probs = model.predict(Xz_val_s)
preds = probs.argmax(axis=1)

print("Val samples:", len(y_val))
print("Val accuracy:", accuracy_score(y_val, preds))
print("Classification report:")
print(classification_report(y_val, preds, digits=4))
