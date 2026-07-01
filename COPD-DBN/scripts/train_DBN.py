# scripts/train_DBN.py
"""
Complete DBN training script with RBM pretraining and Keras fine-tuning.
Includes per-epoch exponential LR decay and LR logging in history.

Expected files (features folder):
  X_train.npy, y_train.npy
  X_val.npy,   y_val.npy
  X_test.npy,  y_test.npy

Outputs:
  models/dbn_best.h5
  models/dbn_final.h5
  models/scaler.save
  results/results.json
  results/history.json
  results/history.csv
  plots/training_history.png
  plots/roc_curves.png
  plots/confusion_matrices.png
  results/misclassified_{split}.csv

Changes from previous version:
  - dropout_rate: 0.4 -> 0.5
  - l2_lambda: 0.005 -> 0.01
  - early_stopping_patience: 15 -> 8
  - hidden_layers: [256, 128] -> [256, 192, 128]  (smoother compression)
  - rbm_epochs: 15 -> 30  (more thorough pretraining)
  - Added val/test distribution check to diagnose distribution mismatch
"""
import os, json, csv
from pathlib import Path
from datetime import datetime
import numpy as np
import joblib
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd

from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_class_weight
from sklearn.metrics import (classification_report, accuracy_score, precision_score,
                             recall_score, f1_score, roc_auc_score, confusion_matrix,
                             roc_curve)

import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense, Dropout, BatchNormalization
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import (EarlyStopping, ReduceLROnPlateau,
                                        ModelCheckpoint, LearningRateScheduler, Callback)
from tensorflow.keras.regularizers import l2

# reproducibility
np.random.seed(42)
tf.random.set_seed(42)

# Paths (adjust if needed)
PROJECT_ROOT = Path(r"D:\BS Computer Science\FYP\COPD-DBN")
FEATURES_DIR = PROJECT_ROOT / "features"
MODELS_DIR = PROJECT_ROOT / "models"
RESULTS_DIR = PROJECT_ROOT / "results"
PLOTS_DIR = PROJECT_ROOT / "plots"
for d in (MODELS_DIR, RESULTS_DIR, PLOTS_DIR):
    d.mkdir(parents=True, exist_ok=True)

# ================= CONFIG =================
CONFIG = {
    'hidden_layers': [256, 192, 128],
    'dropout_rate': 0.35,        # was 0.5 (too aggressive) — original was 0.4
    'l2_lambda': 0.001,          # was 0.01 (too aggressive) — original was 0.005
    'epochs': 100,
    'batch_size': 32,
    'initial_lr': 0.001,
    'min_lr': 1e-06,
    'early_stopping_patience': 12,  # was 8 (too short) — give it more room
    'reduce_lr_patience': 5,
    'reduce_lr_factor': 0.5,
    'rbm_epochs': 30,
    'rbm_lr': 0.001,
    'rbm_batch_size': 64,
}

# ================= RBM Implementation =================
class RBM:
    def __init__(self, n_visible, n_hidden, learning_rate=1e-3):
        self.n_visible = n_visible
        self.n_hidden = n_hidden
        self.lr = learning_rate
        limit = np.sqrt(6.0 / (n_visible + n_hidden))
        self.W = np.random.uniform(-limit, limit, (n_visible, n_hidden)).astype(np.float32)
        self.vb = np.zeros(n_visible, dtype=np.float32)
        self.hb = np.zeros(n_hidden, dtype=np.float32)

    def sigmoid(self, x):
        return 1.0 / (1.0 + np.exp(-np.clip(x, -500, 500)))

    def forward(self, v):
        return self.sigmoid(np.dot(v, self.W) + self.hb)

    def backward(self, h):
        return self.sigmoid(np.dot(h, self.W.T) + self.vb)

    def train_step(self, v0, k=1):
        h0 = self.forward(v0)
        h0_sample = (h0 > np.random.random(h0.shape)).astype(np.float32)
        vk = v0.copy()
        for _ in range(k):
            hk = self.forward(vk)
            hk_sample = (hk > np.random.random(hk.shape)).astype(np.float32)
            vk = self.backward(hk_sample)
        hk_final = self.forward(vk)
        batch = v0.shape[0]
        dW = (np.dot(v0.T, h0) - np.dot(vk.T, hk_final)) / batch
        dvb = np.mean(v0 - vk, axis=0)
        dhb = np.mean(h0 - hk_final, axis=0)
        self.W += self.lr * dW
        self.vb += self.lr * dvb
        self.hb += self.lr * dhb
        return float(np.mean((v0 - vk) ** 2))

    def fit(self, X, epochs=10, batch_size=64, verbose=True):
        n = X.shape[0]
        for ep in range(epochs):
            errs = []
            idx = np.random.permutation(n)
            for i in range(0, n, batch_size):
                batch = X[idx[i:i+batch_size]]
                if batch.size == 0:
                    continue
                errs.append(self.train_step(batch))
            if verbose:
                print(f"  RBM epoch {ep+1}/{epochs} - recon_err={np.mean(errs):.6f}")
        return self

    def transform(self, X):
        return self.forward(X)

# ================= Model Builder =================
def build_keras_dbn(layers, dropout=0.5, l2_reg=0.01):
    model = Sequential(name="DBN_Classifier")
    for i, (n_in, n_out) in enumerate(zip(layers[:-2], layers[1:-1])):
        if i == 0:
            model.add(Dense(n_out,
                            input_shape=(n_in,),
                            activation='relu',
                            kernel_regularizer=l2(l2_reg),
                            kernel_initializer='he_normal',
                            name=f"hidden_{i+1}"))
        else:
            model.add(Dense(n_out,
                            activation='relu',
                            kernel_regularizer=l2(l2_reg),
                            kernel_initializer='he_normal',
                            name=f"hidden_{i+1}"))
        model.add(BatchNormalization(name=f"bn_{i+1}"))
        model.add(Dropout(dropout, name=f"dropout_{i+1}"))
    model.add(Dense(layers[-1], activation='softmax', name='output'))
    return model

# ================= Data loading =================
def load_splits():
    try:
        X_train = np.load(FEATURES_DIR / "X_train.npy")
        y_train = np.load(FEATURES_DIR / "y_train.npy")
        X_val   = np.load(FEATURES_DIR / "X_val.npy")
        y_val   = np.load(FEATURES_DIR / "y_val.npy")
        X_test  = np.load(FEATURES_DIR / "X_test.npy")
        y_test  = np.load(FEATURES_DIR / "y_test.npy")
        print("Loaded splits:")
        print(f" X_train: {X_train.shape}, y_train: {y_train.shape}")
        print(f" X_val:   {X_val.shape}, y_val:   {y_val.shape}")
        print(f" X_test:  {X_test.shape}, y_test:  {y_test.shape}")
        return X_train, y_train, X_val, y_val, X_test, y_test
    except Exception as e:
        print(f"Error loading .npy files from {FEATURES_DIR}:", e)
        raise

# ================= Distribution check =================
# ADDED: Checks class proportions across splits to catch distribution mismatch
# that could explain val acc >> test acc (e.g. 98.3% vs 94.9%)
def check_split_distributions(y_train, y_val, y_test):
    """
    Prints class distribution across all splits.
    A large gap in class proportions between val and test suggests
    the val set is not representative of the test distribution,
    which inflates val accuracy during hyperparameter tuning.
    """
    print("\n--- Split Distribution Check ---")
    classes = np.unique(np.concatenate([y_train, y_val, y_test]))
    header = f"{'Class':<8} {'Train %':>10} {'Val %':>10} {'Test %':>10}"
    print(header)
    print("-" * len(header))
    for c in classes:
        t_pct = 100.0 * np.sum(y_train == c) / len(y_train)
        v_pct = 100.0 * np.sum(y_val   == c) / len(y_val)
        te_pct= 100.0 * np.sum(y_test  == c) / len(y_test)
        flag = "  <-- WARNING: >5% gap" if abs(v_pct - te_pct) > 5 else ""
        print(f"  {int(c):<6} {t_pct:>9.1f}% {v_pct:>9.1f}% {te_pct:>9.1f}%{flag}")
    print()

# ================= LR schedule + logger =================
def make_exponential_decay(initial_lr, min_lr, epochs):
    if initial_lr <= 0 or min_lr <= 0:
        raise ValueError("initial_lr and min_lr must be positive")
    if min_lr >= initial_lr:
        return lambda epoch, lr=None: float(initial_lr)
    decay_rate = (min_lr / float(initial_lr)) ** (1.0 / max(1, epochs))
    def lr_fn(epoch, lr=None):
        return float(initial_lr * (decay_rate ** epoch))
    return lr_fn

class LRLogger(Callback):
    def on_train_begin(self, logs=None):
        self.lrs = []
    def on_epoch_end(self, epoch, logs=None):
        opt = self.model.optimizer
        lr = float(tf.keras.backend.get_value(opt.learning_rate))
        self.lrs.append(lr)

# ================= Evaluation helpers =================
def save_misclassified(y_true, y_pred, X, out_csv):
    mis_idx = np.where(y_true != y_pred)[0]
    rows = []
    for idx in mis_idx:
        rows.append({'index': int(idx), 'true': int(y_true[idx]), 'pred': int(y_pred[idx])})
    if rows:
        df = pd.DataFrame(rows)
        df.to_csv(out_csv, index=False)
        print(f"Saved misclassified list -> {out_csv}")
    else:
        print("No misclassified samples to save for", out_csv)

def evaluate_split(model, X, y, scaler, split_name='Test'):
    X_scaled = scaler.transform(X)
    y_pred_proba = model.predict(X_scaled, verbose=0)
    y_pred = np.argmax(y_pred_proba, axis=1)
    if y_pred_proba.shape[1] == 2:
        y_prob = y_pred_proba[:, 1]
    else:
        y_prob = np.max(y_pred_proba, axis=1)
    acc = accuracy_score(y, y_pred)
    prec = precision_score(y, y_pred, average='macro', zero_division=0)
    rec = recall_score(y, y_pred, average='macro', zero_division=0)
    f1 = f1_score(y, y_pred, average='macro', zero_division=0)
    try:
        if len(np.unique(y)) == 2:
            roc = roc_auc_score(y, y_prob)
        else:
            roc = roc_auc_score(y, y_pred_proba, multi_class='ovr', average='macro')
    except:
        roc = None
    print(f"\n--- {split_name.upper()} ---")
    roc_str = f"{roc:.4f}" if roc is not None else "N/A"
    print(f"Samples: {len(y)}  Accuracy: {acc:.4f}  ROC AUC: {roc_str}")
    print(f"\nConfusion matrix:\n{confusion_matrix(y, y_pred)}")
    print(f"\nClassification report:\n{classification_report(y, y_pred, digits=4)}")
    save_misclassified(y, y_pred, X, RESULTS_DIR / f"misclassified_{split_name.lower()}.csv")
    return {
        'accuracy': acc,
        'precision': prec,
        'recall': rec,
        'f1': f1,
        'roc_auc': roc,
        'y_true': y,
        'y_pred': y_pred,
        'y_pred_proba': y_prob
    }

# ================= Plot helpers =================
def plot_training_history(history, save_path):
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    axes[0,0].plot(history.history['accuracy'], label='Train', marker='o')
    axes[0,0].plot(history.history['val_accuracy'], label='Val', marker='s')
    axes[0,0].set_title('Accuracy'); axes[0,0].legend(); axes[0,0].grid(True)
    axes[0,1].plot(history.history['loss'], label='Train', marker='o')
    axes[0,1].plot(history.history['val_loss'], label='Val', marker='s')
    axes[0,1].set_title('Loss'); axes[0,1].legend(); axes[0,1].grid(True)
    if 'lr' in history.history:
        axes[1,0].plot(history.history['lr'], label='LR', marker='o')
        axes[1,0].set_title('Learning Rate (per epoch)')
        axes[1,0].set_yscale('log'); axes[1,0].grid(True)
    train_acc = np.array(history.history['accuracy'])
    val_acc = np.array(history.history['val_accuracy'])
    gap = train_acc - val_acc
    axes[1,1].plot(gap, marker='o', color='red')
    axes[1,1].axhline(0, color='k', ls='--')
    axes[1,1].set_title('Train - Val Accuracy (gap)'); axes[1,1].grid(True)
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"Training history saved to {save_path}")
    plt.close()

def plot_roc_curves(results_dict, save_path):
    plt.figure(figsize=(8,8))
    for name, res in results_dict.items():
        if res['roc_auc'] is not None:
            fpr, tpr, _ = roc_curve(res['y_true'], res['y_pred_proba'])
            plt.plot(fpr, tpr, label=f"{name} (AUC={res['roc_auc']:.4f})")
    plt.plot([0,1],[0,1],'k--')
    plt.xlabel('FPR'); plt.ylabel('TPR'); plt.title('ROC Curves'); plt.legend(); plt.grid(True)
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"ROC curves saved to {save_path}")
    plt.close()

def plot_confusion_matrices(results_dict, save_path):
    fig, axes = plt.subplots(1, len(results_dict), figsize=(5*len(results_dict),4))
    if len(results_dict) == 1:
        axes = [axes]
    for ax, (name, res) in zip(axes, results_dict.items()):
        cm = confusion_matrix(res['y_true'], res['y_pred'])
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', ax=ax)
        ax.set_title(f"{name} Confusion Matrix")
        ax.set_xlabel('Predicted'); ax.set_ylabel('Actual')
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"Confusion matrices saved to {save_path}")
    plt.close()

# ================= Main =================
def main():
    print("\n=== DBN TRAINING (RBM pretrain + Keras fine-tune) ===\n")
    print("Config:")
    for k,v in CONFIG.items():
        print(f"  {k}: {v}")
    print()

    # Load data
    X_train, y_train, X_val, y_val, X_test, y_test = load_splits()

    # ADDED: Check class distribution across splits before any training
    check_split_distributions(y_train, y_val, y_test)

    # Scale
    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_val_s = scaler.transform(X_val)
    X_test_s = scaler.transform(X_test)
    joblib.dump(scaler, MODELS_DIR / "scaler.save")
    print(f"Saved scaler -> {MODELS_DIR/'scaler.save'}")

    # class weights
    classes = np.unique(y_train)
    cw = compute_class_weight("balanced", classes=classes, y=y_train)
    class_weight = {int(c): float(w) for c, w in zip(classes, cw)}
    print("Class weights:", class_weight)

    # architecture
    input_dim = X_train_s.shape[1]
    n_classes = len(np.unique(y_train))
    layers = [input_dim] + CONFIG['hidden_layers'] + [n_classes]
    print("Network layers:", layers)

    # RBM pretraining
    print("\n--- RBM Pretraining ---")
    dbn_rbms = []
    current = X_train_s.copy()
    for i, hidden in enumerate(CONFIG['hidden_layers']):
        n_in = layers[i]
        n_out = layers[i+1]
        print(f"RBM {i+1}: {n_in} -> {n_out}")
        rbm = RBM(n_visible=n_in, n_hidden=n_out, learning_rate=CONFIG['rbm_lr'])
        rbm.fit(current, epochs=CONFIG['rbm_epochs'], batch_size=CONFIG['rbm_batch_size'])
        dbn_rbms.append(rbm)
        current = rbm.transform(current)

    # Build keras model
    print("\n--- Build Keras model ---")
    model = build_keras_dbn(layers, dropout=CONFIG['dropout_rate'], l2_reg=CONFIG['l2_lambda'])

    # Initialize from RBMs (if sizes match)
    print("Initializing hidden layers from RBMs (if possible)...")
    for i, rbm in enumerate(dbn_rbms):
        layer_name = f"hidden_{i+1}"
        try:
            layer = model.get_layer(layer_name)
            layer.set_weights([rbm.W.astype(np.float32), rbm.hb.astype(np.float32)])
            print(f"  Initialized {layer_name}")
        except Exception as e:
            print(f"  Could not init {layer_name}: {e}")

    # LR scheduler + logger
    lr_fn = make_exponential_decay(CONFIG['initial_lr'], CONFIG['min_lr'], CONFIG['epochs'])
    lr_scheduler = LearningRateScheduler(lr_fn, verbose=1)
    lr_logger = LRLogger()

    model.compile(optimizer=Adam(learning_rate=CONFIG['initial_lr']),
                  loss='sparse_categorical_crossentropy',
                  metrics=['accuracy'])
    model.summary()

    # callbacks
    callbacks = [
        ModelCheckpoint(MODELS_DIR / "dbn_best.h5", monitor='val_accuracy', save_best_only=True, verbose=1),
        EarlyStopping(monitor='val_accuracy', patience=CONFIG['early_stopping_patience'], restore_best_weights=True, verbose=1),
        ReduceLROnPlateau(monitor='val_loss', factor=CONFIG['reduce_lr_factor'], patience=CONFIG['reduce_lr_patience'], min_lr=CONFIG['min_lr'], verbose=1),
        lr_scheduler,
        lr_logger
    ]

    # Fit
    history = model.fit(
        X_train_s, y_train,
        validation_data=(X_val_s, y_val),
        epochs=CONFIG['epochs'],
        batch_size=CONFIG['batch_size'],
        class_weight=class_weight,
        callbacks=callbacks,
        verbose=1
    )

    history.history['lr'] = [float(x) for x in lr_logger.lrs]

    # Save history to JSON and CSV
    hist_json_path = RESULTS_DIR / "history.json"
    with open(hist_json_path, "w") as f:
        json.dump(history.history, f, indent=2)
    print(f"Saved history JSON -> {hist_json_path}")

    hist_csv_path = RESULTS_DIR / "history.csv"
    keys = list(history.history.keys())
    epochs = len(history.history[keys[0]])
    with open(hist_csv_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["epoch"] + keys)
        for e in range(epochs):
            row = [e+1] + [history.history[k][e] for k in keys]
            writer.writerow(row)
    print(f"Saved history CSV -> {hist_csv_path}")

    if 'val_accuracy' in history.history:
        val_accs = history.history['val_accuracy']
        best_idx = int(np.argmax(val_accs))
        best_epoch = best_idx + 1
        best_val_acc = val_accs[best_idx]
        best_val_loss = history.history.get('val_loss', [None]*len(val_accs))[best_idx]
        train_acc_at_best = history.history.get('accuracy', [None]*len(val_accs))[best_idx]
        print(f"\n*** Best epoch (by val_accuracy): {best_epoch}")
        print(f"    train_accuracy = {train_acc_at_best}, val_accuracy = {best_val_acc}, val_loss = {best_val_loss}")
    else:
        print("val_accuracy not in history; cannot determine best epoch")

    print("\n--- EVALUATION ON ALL SPLITS ---")
    train_results = evaluate_split(model, X_train, y_train, scaler, 'Train')
    val_results = evaluate_split(model, X_val, y_val, scaler, 'Validation')
    test_results = evaluate_split(model, X_test, y_test, scaler, 'Test')

    train_val_gap = train_results['accuracy'] - val_results['accuracy']
    train_test_gap = train_results['accuracy'] - test_results['accuracy']
    print("\nOverfitting summary:")
    print(f"  Train acc: {train_results['accuracy']:.4f}, Val acc: {val_results['accuracy']:.4f}, Test acc: {test_results['accuracy']:.4f}")
    print(f"  Train-Val gap: {train_val_gap:.4f}, Train-Test gap: {train_test_gap:.4f}")

    plot_training_history(history, PLOTS_DIR / "training_history.png")
    plot_roc_curves({'Train': train_results, 'Validation': val_results, 'Test': test_results}, PLOTS_DIR / "roc_curves.png")
    plot_confusion_matrices({'Train': train_results, 'Validation': val_results, 'Test': test_results}, PLOTS_DIR / "confusion_matrices.png")

    model.save(MODELS_DIR / "dbn_final.h5")
    print(f"Saved final model -> {MODELS_DIR/'dbn_final.h5'}")

    results = {
        "date": datetime.now().isoformat(),
        "config": CONFIG,
        "best_epoch": best_epoch if 'val_accuracy' in history.history else None,
        "train": {"accuracy": float(train_results['accuracy']), "samples": int(len(y_train))},
        "validation": {"accuracy": float(val_results['accuracy']), "samples": int(len(y_val))},
        "test": {"accuracy": float(test_results['accuracy']), "samples": int(len(y_test))},
        "overfitting": {"train_val_gap": float(train_val_gap), "train_test_gap": float(train_test_gap)}
    }
    with open(RESULTS_DIR / "results.json", "w") as f:
        json.dump(results, f, indent=2)
    print(f"Saved results -> {RESULTS_DIR/'results.json'}")

    print("\n=== TRAINING COMPLETE ===\n")

if __name__ == "__main__":
    main()