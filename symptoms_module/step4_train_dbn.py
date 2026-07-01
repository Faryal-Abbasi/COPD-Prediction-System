import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
from sklearn.metrics import confusion_matrix, classification_report, accuracy_score
from sklearn.utils.class_weight import compute_class_weight
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold
from imblearn.over_sampling import SMOTE
from collections import Counter
import joblib
import copy
import os

# ==============================
# 1. Load ALL Data
# ==============================

X_train = np.load("data/splits/X_train.npy")
X_val   = np.load("data/splits/X_val.npy")
X_test  = np.load("data/splits/X_test.npy")

y_train = np.load("data/splits/y_train.npy")
y_val   = np.load("data/splits/y_val.npy")
y_test  = np.load("data/splits/y_test.npy")

# Combine ALL non-test data for cross-validation
X_all = np.concatenate([X_train, X_val], axis=0)
y_all = np.concatenate([y_train, y_val], axis=0)

print("="*55)
print("COPD DBN CLASSIFIER — with Stratified K-Fold CV")
print("="*55)
print(f"Total samples (train+val): {X_all.shape[0]}")
print(f"Test samples: {X_test.shape[0]}")
print(f"Features: {X_all.shape[1]}")
print(f"Classes: {len(np.unique(y_all))}")
print(f"Class distribution: {Counter(y_all.tolist())}")

num_classes = len(np.unique(y_all))
input_size  = X_all.shape[1]
hidden1     = 32
hidden2     = 16

os.makedirs("models", exist_ok=True)

# ==============================
# 2. RBM Definition
# ==============================

class RBM(nn.Module):
    def __init__(self, n_visible, n_hidden):
        super().__init__()
        self.W      = nn.Parameter(torch.randn(n_hidden, n_visible) * 0.1)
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
        h1_prob, _  = self.sample_h(v1)

        positive_grad = torch.matmul(h0_prob.t(), v0)
        negative_grad = torch.matmul(h1_prob.t(), v1)

        self.W.data      += lr * (positive_grad - negative_grad) / v0.size(0)
        self.v_bias.data += lr * torch.mean(v0 - v1, dim=0)
        self.h_bias.data += lr * torch.mean(h0_prob - h1_prob, dim=0)

        return torch.mean((v0 - v1) ** 2).item()

# ==============================
# 3. DBN Definition
# ==============================

class DBN(nn.Module):
    def __init__(self, input_size, hidden1, hidden2, num_classes, rbm1, rbm2):
        super().__init__()
        self.fc1   = nn.Linear(input_size, hidden1)
        self.bn1   = nn.BatchNorm1d(hidden1)
        self.drop1 = nn.Dropout(0.2)

        self.fc2   = nn.Linear(hidden1, hidden2)
        self.bn2   = nn.BatchNorm1d(hidden2)
        self.drop2 = nn.Dropout(0.2)

        self.out   = nn.Linear(hidden2, num_classes)

        self.fc1.weight.data.copy_(rbm1.W.data)
        self.fc1.bias.data.copy_(rbm1.h_bias.data)
        self.fc2.weight.data.copy_(rbm2.W.data)
        self.fc2.bias.data.copy_(rbm2.h_bias.data)

        nn.init.xavier_uniform_(self.out.weight)
        nn.init.zeros_(self.out.bias)

    def forward(self, x):
        x = self.drop1(torch.relu(self.bn1(self.fc1(x))))
        x = self.drop2(torch.relu(self.bn2(self.fc2(x))))
        return self.out(x)

# ==============================
# 4. Helper: Pretrain RBMs
# ==============================

def pretrain_rbms(X_tensor, y_tensor, input_size, hidden1, hidden2, batch_size=16, rbm_epochs=100):
    loader = DataLoader(TensorDataset(X_tensor, y_tensor), batch_size=batch_size, shuffle=True)

    rbm1 = RBM(input_size, hidden1)
    for epoch in range(rbm_epochs):
        for xb, _ in loader:
            rbm1.contrastive_divergence(xb, lr=0.01)

    with torch.no_grad():
        h1_prob, _ = rbm1.sample_h(X_tensor)

    h1_loader = DataLoader(TensorDataset(h1_prob, y_tensor), batch_size=batch_size, shuffle=True)

    rbm2 = RBM(hidden1, hidden2)
    for epoch in range(rbm_epochs):
        for xb, _ in h1_loader:
            rbm2.contrastive_divergence(xb, lr=0.01)

    return rbm1, rbm2

# ==============================
# 5. Helper: Train DBN
# ==============================

def train_dbn(model, X_tr, y_tr, X_vl, y_vl, class_weights_tensor,
              epochs=200, patience=25, batch_size=16):

    loader = DataLoader(
        TensorDataset(torch.FloatTensor(X_tr), torch.LongTensor(y_tr)),
        batch_size=batch_size, shuffle=True
    )

    X_val_t = torch.FloatTensor(X_vl)

    criterion = nn.CrossEntropyLoss(weight=class_weights_tensor)
    optimizer = optim.Adam(model.parameters(), lr=0.001, weight_decay=1e-4)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='max', patience=15, factor=0.5)

    best_val_acc = 0.0
    best_state   = copy.deepcopy(model.state_dict())
    counter      = 0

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
            val_acc  = accuracy_score(y_vl, preds.numpy())

        scheduler.step(val_acc)

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            best_state   = copy.deepcopy(model.state_dict())
            counter      = 0
        else:
            counter += 1
            if counter >= patience:
                break

    model.load_state_dict(best_state)
    return model, best_val_acc

# ==============================
# 6. Stratified K-Fold CV
# ==============================

skf          = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
fold_accs    = []
all_preds    = []
all_labels   = []

print("\n" + "="*55)
print("5-FOLD CROSS VALIDATION")
print("="*55)

for fold, (train_idx, val_idx) in enumerate(skf.split(X_all, y_all)):

    print(f"\n--- Fold {fold+1}/5 ---")

    X_tr_raw, y_tr_raw = X_all[train_idx], y_all[train_idx]
    X_vl_raw, y_vl_raw = X_all[val_idx],   y_all[val_idx]

    # SMOTE on training fold only
    min_count = min(Counter(y_tr_raw.tolist()).values())
    k = min(5, min_count - 1)
    smote = SMOTE(random_state=42, k_neighbors=k)
    X_tr_sm, y_tr_sm = smote.fit_resample(X_tr_raw, y_tr_raw)

    # Normalize
    sc = StandardScaler()
    X_tr_sc = sc.fit_transform(X_tr_sm)
    X_vl_sc = sc.transform(X_vl_raw)

    # Class weights
    cw = compute_class_weight("balanced", classes=np.unique(y_tr_sm), y=y_tr_sm)
    cw_tensor = torch.FloatTensor(cw)

    # Pretrain RBMs
    X_tr_tensor = torch.FloatTensor(X_tr_sc)
    y_tr_tensor = torch.LongTensor(y_tr_sm)
    rbm1, rbm2  = pretrain_rbms(X_tr_tensor, y_tr_tensor, input_size, hidden1, hidden2)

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

print("\n" + "="*55)
print("CROSS-VALIDATION RESULTS")
print("="*55)
print(f"Fold Accuracies: {[f'{a:.4f}' for a in fold_accs]}")
print(f"Mean CV Accuracy: {np.mean(fold_accs):.4f} ± {np.std(fold_accs):.4f}")

print("\nOverall CV Confusion Matrix:")
print(confusion_matrix(all_labels, all_preds))
print("\nOverall CV Classification Report:")
print(classification_report(all_labels, all_preds, zero_division=0))

# ==============================
# 7. Train Final Model on ALL Data
#    Then evaluate on held-out test
# ==============================

print("="*55)
print("FINAL MODEL — Trained on ALL train+val data")
print("="*55)

# SMOTE on all data
min_count = min(Counter(y_all.tolist()).values())
k = min(5, min_count - 1)
smote = SMOTE(random_state=42, k_neighbors=k)
X_all_sm, y_all_sm = smote.fit_resample(X_all, y_all)

# Normalize
final_scaler = StandardScaler()
X_all_sc = final_scaler.fit_transform(X_all_sm)
X_test_sc = final_scaler.transform(X_test)
joblib.dump(final_scaler, "models/symptoms_scaler.save")

# Split a small val set for early stopping
from sklearn.model_selection import train_test_split
X_final_tr, X_final_vl, y_final_tr, y_final_vl = train_test_split(
    X_all_sc, y_all_sm, test_size=0.15, random_state=42, stratify=y_all_sm
)

cw_final   = compute_class_weight("balanced", classes=np.unique(y_final_tr), y=y_final_tr)
cw_tensor  = torch.FloatTensor(cw_final)

X_ft = torch.FloatTensor(X_final_tr)
y_ft = torch.LongTensor(y_final_tr)

rbm1_f, rbm2_f = pretrain_rbms(X_ft, y_ft, input_size, hidden1, hidden2, rbm_epochs=100)

final_model = DBN(input_size, hidden1, hidden2, num_classes, rbm1_f, rbm2_f)
final_model, best_val = train_dbn(final_model, X_final_tr, y_final_tr, X_final_vl, y_final_vl, cw_tensor)

torch.save(final_model.state_dict(), "models/dbn_best_model.pt")
print(f"Final model saved → models/dbn_best_model.pt")

# Test evaluation
final_model.eval()
with torch.no_grad():
    _, y_pred = torch.max(final_model(torch.FloatTensor(X_test_sc)), 1)

y_pred_np = y_pred.numpy()

print("\nConfusion Matrix (Test):")
cm = confusion_matrix(y_test, y_pred_np)
print(cm)

print("\nClassification Report (Test):")
print(classification_report(y_test, y_pred_np, zero_division=0))

print(f"Final Test Accuracy: {accuracy_score(y_test, y_pred_np):.4f}")
print(f"Mean CV Accuracy (for thesis): {np.mean(fold_accs):.4f} ± {np.std(fold_accs):.4f}")

print("\nPer-Class Accuracy:")
for i in range(num_classes):
    if cm[i].sum() > 0:
        print(f"  Class {i}: {cm[i,i]/cm[i].sum():.4f}  ({cm[i,i]}/{cm[i].sum()} correct)")