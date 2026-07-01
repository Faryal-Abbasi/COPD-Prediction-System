"""
COPD DBN Model Training - V2 (1300 patient dataset)
=====================================================
Complete retraining pipeline with:
- Larger 1300-patient dataset
- SMOTE oversampling
- 5-Fold Stratified Cross-Validation
- RBM pre-training → DBN fine-tuning
- Class-weighted loss
- Early stopping + LR scheduling
"""

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
from sklearn.metrics import confusion_matrix, classification_report, accuracy_score
from sklearn.utils.class_weight import compute_class_weight
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import StratifiedKFold, train_test_split
from imblearn.over_sampling import SMOTE
from collections import Counter
import joblib
import copy
import os

print("=" * 60)
print("COPD DBN CLASSIFIER v2 — 1300 Patient Dataset")
print("=" * 60)

# ==============================
# 1. LOAD & PREPROCESS
# ==============================

DATA_PATH = "data/COPD_dataset_1300.csv"
df = pd.read_csv(DATA_PATH)

features = [
    "AGE", "PackHistory", "CAT", "HAD",
    "gender", "smoking", "Diabetes", "muscular",
    "hypertension", "AtrialFib", "IHD"
]

X = df[features].values.astype(np.float32)
y_raw = df["COPDSEVERITY"].values

# Encode target
label_encoder = LabelEncoder()
y = label_encoder.fit_transform(y_raw)

print(f"Total samples: {len(X)}")
print(f"Features: {X.shape[1]}")
print(f"Classes: {list(label_encoder.classes_)}")
print(f"Class distribution: {Counter(y.tolist())}")

# Save encoder
os.makedirs("models", exist_ok=True)
os.makedirs("saved_models", exist_ok=True)
joblib.dump(label_encoder, "saved_models/symptoms_label_encoder.pkl")

# ==============================
# 2. TRAIN/TEST SPLIT
# ==============================

X_trainval, X_test, y_trainval, y_test = train_test_split(
    X, y, test_size=0.15, random_state=42, stratify=y
)

print(f"\nTrain+Val: {X_trainval.shape[0]}  |  Test: {X_test.shape[0]}")

num_classes = len(np.unique(y))
input_size = X.shape[1]
hidden1 = 64    # Larger hidden layers for more data
hidden2 = 32

# ==============================
# 3. RBM Definition
# ==============================

class RBM(nn.Module):
    def __init__(self, n_visible, n_hidden):
        super().__init__()
        self.W = nn.Parameter(torch.randn(n_hidden, n_visible) * 0.01)
        self.h_bias = nn.Parameter(torch.zeros(n_hidden))
        self.v_bias = nn.Parameter(torch.zeros(n_visible))

    def sample_h(self, v):
        prob = torch.sigmoid(torch.matmul(v, self.W.t()) + self.h_bias)
        return prob, torch.bernoulli(prob)

    def sample_v(self, h):
        prob = torch.sigmoid(torch.matmul(h, self.W) + self.v_bias)
        return prob, torch.bernoulli(prob)

    def contrastive_divergence(self, v0, lr=0.01):
        h0_prob, h0 = self.sample_h(v0)
        v1_prob, v1 = self.sample_v(h0)
        h1_prob, _ = self.sample_h(v1)

        positive_grad = torch.matmul(h0_prob.t(), v0)
        negative_grad = torch.matmul(h1_prob.t(), v1)

        self.W.data += lr * (positive_grad - negative_grad) / v0.size(0)
        self.v_bias.data += lr * torch.mean(v0 - v1, dim=0)
        self.h_bias.data += lr * torch.mean(h0_prob - h1_prob, dim=0)

        return torch.mean((v0 - v1) ** 2).item()


# ==============================
# 4. DBN Definition
# ==============================

class DBN(nn.Module):
    def __init__(self, input_size, hidden1, hidden2, num_classes, rbm1=None, rbm2=None):
        super().__init__()
        self.fc1 = nn.Linear(input_size, hidden1)
        self.bn1 = nn.BatchNorm1d(hidden1)
        self.drop1 = nn.Dropout(0.3)

        self.fc2 = nn.Linear(hidden1, hidden2)
        self.bn2 = nn.BatchNorm1d(hidden2)
        self.drop2 = nn.Dropout(0.3)

        self.out = nn.Linear(hidden2, num_classes)

        # Initialize from RBM pre-training if provided
        if rbm1 is not None:
            self.fc1.weight.data.copy_(rbm1.W.data)
            self.fc1.bias.data.copy_(rbm1.h_bias.data)
        if rbm2 is not None:
            self.fc2.weight.data.copy_(rbm2.W.data)
            self.fc2.bias.data.copy_(rbm2.h_bias.data)

        nn.init.xavier_uniform_(self.out.weight)
        nn.init.zeros_(self.out.bias)

    def forward(self, x):
        x = self.drop1(torch.relu(self.bn1(self.fc1(x))))
        x = self.drop2(torch.relu(self.bn2(self.fc2(x))))
        return self.out(x)


# ==============================
# 5. RBM Pre-training
# ==============================

def pretrain_rbms(X_tensor, input_size, hidden1, hidden2, batch_size=32, rbm_epochs=50):
    loader = DataLoader(TensorDataset(X_tensor), batch_size=batch_size, shuffle=True)

    print("  Pre-training RBM1...")
    rbm1 = RBM(input_size, hidden1)
    for epoch in range(rbm_epochs):
        total_loss = 0
        for (xb,) in loader:
            loss = rbm1.contrastive_divergence(xb, lr=0.01)
            total_loss += loss
        if (epoch + 1) % 25 == 0:
            print(f"    RBM1 Epoch {epoch+1}/{rbm_epochs}, Recon Loss: {total_loss/len(loader):.4f}")

    with torch.no_grad():
        h1_prob, _ = rbm1.sample_h(X_tensor)

    h1_loader = DataLoader(TensorDataset(h1_prob), batch_size=batch_size, shuffle=True)

    print("  Pre-training RBM2...")
    rbm2 = RBM(hidden1, hidden2)
    for epoch in range(rbm_epochs):
        total_loss = 0
        for (xb,) in h1_loader:
            loss = rbm2.contrastive_divergence(xb, lr=0.01)
            total_loss += loss
        if (epoch + 1) % 25 == 0:
            print(f"    RBM2 Epoch {epoch+1}/{rbm_epochs}, Recon Loss: {total_loss/len(h1_loader):.4f}")

    return rbm1, rbm2


# ==============================
# 6. Train DBN
# ==============================

def train_dbn(model, X_tr, y_tr, X_vl, y_vl, class_weights_tensor,
              epochs=300, patience=30, batch_size=32):

    loader = DataLoader(
        TensorDataset(torch.FloatTensor(X_tr), torch.LongTensor(y_tr)),
        batch_size=batch_size, shuffle=True
    )

    X_val_t = torch.FloatTensor(X_vl)

    criterion = nn.CrossEntropyLoss(weight=class_weights_tensor)
    optimizer = optim.Adam(model.parameters(), lr=0.001, weight_decay=1e-4)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='max', patience=15, factor=0.5)

    best_val_acc = 0.0
    best_state = copy.deepcopy(model.state_dict())
    counter = 0

    for epoch in range(epochs):
        model.train()
        for xb, yb in loader:
            optimizer.zero_grad()
            loss = criterion(model(xb), yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()

        model.eval()
        with torch.no_grad():
            _, preds = torch.max(model(X_val_t), 1)
            val_acc = accuracy_score(y_vl, preds.numpy())

        scheduler.step(val_acc)

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            best_state = copy.deepcopy(model.state_dict())
            counter = 0
        else:
            counter += 1
            if counter >= patience:
                break

    model.load_state_dict(best_state)
    return model, best_val_acc


# ==============================
# 7. 5-Fold Cross-Validation
# ==============================

skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
fold_accs = []
all_preds = []
all_labels = []

print("\n" + "=" * 60)
print("5-FOLD CROSS VALIDATION")
print("=" * 60)

for fold, (train_idx, val_idx) in enumerate(skf.split(X_trainval, y_trainval)):
    print(f"\n--- Fold {fold+1}/5 ---")

    X_tr_raw, y_tr_raw = X_trainval[train_idx], y_trainval[train_idx]
    X_vl_raw, y_vl_raw = X_trainval[val_idx], y_trainval[val_idx]

    # SMOTE on training fold only
    min_count = min(Counter(y_tr_raw.tolist()).values())
    k = min(5, min_count - 1)
    smote = SMOTE(random_state=42, k_neighbors=max(1, k))
    X_tr_sm, y_tr_sm = smote.fit_resample(X_tr_raw, y_tr_raw)

    # Scale
    sc = StandardScaler()
    X_tr_sc = sc.fit_transform(X_tr_sm)
    X_vl_sc = sc.transform(X_vl_raw)

    # Class weights
    cw = compute_class_weight("balanced", classes=np.unique(y_tr_sm), y=y_tr_sm)
    cw_tensor = torch.FloatTensor(cw)

    # Pretrain RBMs
    X_tr_tensor = torch.FloatTensor(X_tr_sc)
    rbm1, rbm2 = pretrain_rbms(X_tr_tensor, input_size, hidden1, hidden2)

    # Build & train DBN
    model = DBN(input_size, hidden1, hidden2, num_classes, rbm1, rbm2)
    model, best_val = train_dbn(model, X_tr_sc, y_tr_sm, X_vl_sc, y_vl_raw, cw_tensor)

    # Evaluate on validation fold
    model.eval()
    with torch.no_grad():
        _, preds = torch.max(model(torch.FloatTensor(X_vl_sc)), 1)
        preds_np = preds.numpy()

    fold_acc = accuracy_score(y_vl_raw, preds_np)
    fold_accs.append(fold_acc)
    all_preds.extend(preds_np.tolist())
    all_labels.extend(y_vl_raw.tolist())

    print(f"  Fold {fold+1} Val Accuracy: {fold_acc:.4f}")

print("\n" + "=" * 60)
print("CROSS-VALIDATION RESULTS")
print("=" * 60)
print(f"Fold Accuracies: {[f'{a:.4f}' for a in fold_accs]}")
print(f"Mean CV Accuracy: {np.mean(fold_accs):.4f} ± {np.std(fold_accs):.4f}")

print("\nOverall CV Confusion Matrix:")
print(confusion_matrix(all_labels, all_preds))
print("\nOverall CV Classification Report:")
print(classification_report(all_labels, all_preds, 
      target_names=label_encoder.classes_, zero_division=0))

# ==============================
# 8. FINAL MODEL — Train on ALL train+val, test on held-out
# ==============================

print("=" * 60)
print("FINAL MODEL — Full Training")
print("=" * 60)

# SMOTE on all trainval data
min_count = min(Counter(y_trainval.tolist()).values())
k = min(5, min_count - 1)
smote = SMOTE(random_state=42, k_neighbors=max(1, k))
X_all_sm, y_all_sm = smote.fit_resample(X_trainval, y_trainval)

# Scale
final_scaler = StandardScaler()
X_all_sc = final_scaler.fit_transform(X_all_sm)
X_test_sc = final_scaler.transform(X_test)

# Save scaler
joblib.dump(final_scaler, "models/symptoms_scaler.save")

# Split small val for early stopping
X_final_tr, X_final_vl, y_final_tr, y_final_vl = train_test_split(
    X_all_sc, y_all_sm, test_size=0.1, random_state=42, stratify=y_all_sm
)

cw_final = compute_class_weight("balanced", classes=np.unique(y_final_tr), y=y_final_tr)
cw_tensor = torch.FloatTensor(cw_final)

# Pretrain
X_ft = torch.FloatTensor(X_final_tr)
print("\nPre-training RBMs for final model...")
rbm1_f, rbm2_f = pretrain_rbms(X_ft, input_size, hidden1, hidden2, rbm_epochs=80)

# Build & train final model
final_model = DBN(input_size, hidden1, hidden2, num_classes, rbm1_f, rbm2_f)
final_model, best_val = train_dbn(
    final_model, X_final_tr, y_final_tr, X_final_vl, y_final_vl, cw_tensor,
    epochs=400, patience=40
)

# Save model
torch.save(final_model.state_dict(), "models/dbn_best_model.pt")
print(f"\nFinal model saved → models/dbn_best_model.pt")
print(f"Scaler saved → models/symptoms_scaler.save")
print(f"Label encoder saved → saved_models/symptoms_label_encoder.pkl")

# ==============================
# 9. TEST EVALUATION
# ==============================

final_model.eval()
with torch.no_grad():
    _, y_pred = torch.max(final_model(torch.FloatTensor(X_test_sc)), 1)

y_pred_np = y_pred.numpy()

print("\n" + "=" * 60)
print("FINAL TEST RESULTS")
print("=" * 60)

cm = confusion_matrix(y_test, y_pred_np)
print("\nConfusion Matrix:")
print(cm)

print("\nClassification Report:")
print(classification_report(y_test, y_pred_np,
      target_names=label_encoder.classes_, zero_division=0))

test_acc = accuracy_score(y_test, y_pred_np)
print(f"Final Test Accuracy: {test_acc:.4f}")
print(f"Mean CV Accuracy: {np.mean(fold_accs):.4f} ± {np.std(fold_accs):.4f}")

print("\nPer-Class Accuracy:")
for i in range(num_classes):
    if cm[i].sum() > 0:
        print(f"  {label_encoder.classes_[i]}: {cm[i,i]/cm[i].sum():.4f}  ({cm[i,i]}/{cm[i].sum()} correct)")

print("\n" + "=" * 60)
print("TRAINING COMPLETE!")
print("=" * 60)
