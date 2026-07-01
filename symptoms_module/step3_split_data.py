# symptoms_module/step3_split_data.py

import numpy as np
import os
from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight

# ----------------------------
# Load preprocessed data
# ----------------------------
X = np.load("data/X_scaled.npy")
y = np.load("data/y_encoded.npy")

# ----------------------------
# Split data: Train / Validation / Test
# ----------------------------
# 70% train, 15% validation, 15% test
X_train, X_temp, y_train, y_temp = train_test_split(
    X, y, test_size=0.3, random_state=42, stratify=y
)

X_val, X_test, y_val, y_test = train_test_split(
    X_temp, y_temp, test_size=0.5, random_state=42, stratify=y_temp
)

# ----------------------------
# Compute Class Weights
# ----------------------------
classes = np.unique(y)
class_weights = compute_class_weight(class_weight='balanced', classes=classes, y=y_train)
class_weights_dict = {cls: weight for cls, weight in zip(classes, class_weights)}

# ----------------------------
# Save splits
# ----------------------------
os.makedirs("data/splits", exist_ok=True)

np.save("data/splits/X_train.npy", X_train)
np.save("data/splits/X_val.npy", X_val)
np.save("data/splits/X_test.npy", X_test)
np.save("data/splits/y_train.npy", y_train)
np.save("data/splits/y_val.npy", y_val)
np.save("data/splits/y_test.npy", y_test)

# ----------------------------
# Output
# ----------------------------
print("Training Shape:", X_train.shape)
print("Validation Shape:", X_val.shape)
print("Testing Shape:", X_test.shape)
print("\nClass Weights:\n", class_weights_dict)
