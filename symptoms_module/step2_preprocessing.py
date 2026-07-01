# symptoms_module/step2_preprocessing.py

import pandas as pd
import os
from sklearn.preprocessing import LabelEncoder, StandardScaler
import joblib
import numpy as np

# ----------------------------
# Load Dataset
# ----------------------------
DATA_PATH = os.path.join("data", "Symptoms dataset.csv")
df = pd.read_csv(DATA_PATH)

# Drop unnecessary columns
drop_cols = [
    'ID',
    'MWT1', 'MWT2', 'MWT1Best',
    'FEV1', 'FEV1PRED',
    'FVC', 'FVCPRED',
    'SGRQ'
]
df = df.drop(columns=drop_cols)

# ----------------------------
# Select Features
# ----------------------------
features = [
    'AGE',
    'PackHistory',
    'CAT',
    'HAD',
    'gender',
    'smoking',
    'Diabetes',
    'muscular',
    'hypertension',
    'AtrialFib',
    'IHD'
]

X = df[features]
y = df['COPDSEVERITY']

# ----------------------------
# Encode Target (Multi-class)
# ----------------------------
label_encoder = LabelEncoder()
y_encoded = label_encoder.fit_transform(y)

print("\nEncoded Classes:")
for i, class_name in enumerate(label_encoder.classes_):
    print(f"{class_name} -> {i}")

# Save encoder
os.makedirs("saved_models", exist_ok=True)
joblib.dump(label_encoder, "saved_models/symptoms_label_encoder.pkl")

# ----------------------------
# Scale Features
# ----------------------------
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# Save scaler
joblib.dump(scaler, "saved_models/symptoms_scaler.pkl")

# ----------------------------
# Save preprocessed data for step3
# ----------------------------
os.makedirs("data", exist_ok=True)

np.save("data/X_scaled.npy", X_scaled)
np.save("data/y_encoded.npy", y_encoded)

# ----------------------------
# Final Output Check
# ----------------------------
print("\nScaled Feature Shape:", X_scaled.shape)
print("Encoded Target Shape:", y_encoded.shape)
print("\nPreprocessed data saved to 'data/X_scaled.npy' and 'data/y_encoded.npy'")
print("Scaler saved to 'saved_models/symptoms_scaler.pkl'")
print("Label encoder saved to 'saved_models/symptoms_label_encoder.pkl'")


import os
import numpy as np

# Ensure the folder exists
os.makedirs("data", exist_ok=True)

# Save the processed features and target
np.save("data/X_scaled.npy", X_scaled)
np.save("data/y_encoded.npy", y_encoded)

print("Saved X_scaled.npy and y_encoded.npy in data/ folder.")