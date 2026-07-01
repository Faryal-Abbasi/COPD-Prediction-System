# scripts/evaluate_all_splits.py
"""
Evaluate trained DBN model on train, val, test splits.
Saves:
 - results/confusion_train.png / confusion_val.png / confusion_test.png
 - results/classification_report.txt
 - results/misclassified_{split}.csv  (indices and true/pred/probs)
 - prints metrics to console
"""
import os, csv, json
from pathlib import Path
import numpy as np
import joblib
import matplotlib.pyplot as plt
from sklearn.metrics import confusion_matrix, classification_report, roc_auc_score, roc_curve, precision_recall_curve, average_precision_score, ConfusionMatrixDisplay
from tensorflow.keras.models import load_model

# Adjust root if needed
PROJECT_ROOT = Path(r"D:\BS Computer Science\FYP\COPD-DBN")
FEATURES_DIR = PROJECT_ROOT / "features"
MODELS_DIR = PROJECT_ROOT / "models"
RESULTS_DIR = PROJECT_ROOT / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# Files
MODEL_PATH = MODELS_DIR / "dbn_final.h5"
SCALER_PATH = MODELS_DIR / "scaler.save"

# Splits to evaluate and expected files
SPLITS = {
    "train": (FEATURES_DIR / "X_train.npy", FEATURES_DIR / "y_train.npy"),
    "val":   (FEATURES_DIR / "X_val.npy",   FEATURES_DIR / "y_val.npy"),
    "test":  (FEATURES_DIR / "X_test.npy",  FEATURES_DIR / "y_test.npy"),
}

def load_model_and_scaler():
    try:
        model = load_model(MODEL_PATH)
    except Exception as e:
        raise RuntimeError(f"Could not load model: {MODEL_PATH} -> {e}")
    try:
        scaler = joblib.load(SCALER_PATH)
    except Exception as e:
        raise RuntimeError(f"Could not load scaler: {SCALER_PATH} -> {e}")
    return model, scaler

def evaluate_split(name, X, y, model, scaler, save_misclassified=True):
    Xs = scaler.transform(X)
    probs = model.predict(Xs)
    preds = probs.argmax(axis=1)
    # For binary: use probs[:,1] as positive class probability
    pos_prob = probs[:,1] if probs.shape[1] > 1 else probs.ravel()

    cm = confusion_matrix(y, preds)
    report = classification_report(y, preds, digits=4)
    acc = np.mean(preds == y)
    try:
        roc = roc_auc_score(y, pos_prob) if len(np.unique(y))==2 else None
    except Exception:
        roc = None

    # Print summary
    print(f"\n--- {name.upper()} ---")
    print(f"Samples: {len(y)}  Accuracy: {acc:.4f}  ROC AUC: {roc}")
    print("Confusion matrix:\n", cm)
    print("Classification report:\n", report)

    # Save confusion matrix plot
    disp = ConfusionMatrixDisplay(cm, display_labels=['Non-COPD','COPD'])
    fig, ax = plt.subplots(figsize=(5,4))
    disp.plot(ax=ax, cmap='Blues', values_format='d')
    ax.set_title(f"{name.capitalize()} Confusion Matrix")
    fig.savefig(RESULTS_DIR / f"confusion_{name}.png", bbox_inches='tight', dpi=200)
    plt.close(fig)

    # Save PR & ROC for test only
    if name == "test":
        if roc is not None:
            fpr, tpr, _ = roc_curve(y, pos_prob)
            fig, ax = plt.subplots(figsize=(5,4))
            ax.plot(fpr, tpr, label=f"AUC={roc:.4f}")
            ax.plot([0,1],[0,1],'k--', alpha=0.5)
            ax.set_title("ROC Curve (test)")
            ax.set_xlabel("FPR"); ax.set_ylabel("TPR")
            ax.legend()
            fig.savefig(RESULTS_DIR / "roc_test.png", dpi=200, bbox_inches='tight')
            plt.close(fig)
        prec, rec, _ = precision_recall_curve(y, pos_prob)
        ap = average_precision_score(y, pos_prob)
        fig, ax = plt.subplots(figsize=(5,4))
        ax.plot(rec, prec, label=f"AP={ap:.4f}")
        ax.set_xlabel("Recall"); ax.set_ylabel("Precision"); ax.set_title("PR Curve (test)")
        ax.legend()
        fig.savefig(RESULTS_DIR / "pr_test.png", dpi=200, bbox_inches='tight')
        plt.close(fig)

    # Save misclassified indices and probabilities
    if save_misclassified:
        mis_idx = np.where(preds != y)[0]
        fname = RESULTS_DIR / f"misclassified_{name}.csv"
        with open(fname, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["index", "true", "pred", "prob_pos"])
            for i in mis_idx:
                writer.writerow([int(i), int(y[i]), int(preds[i]), float(pos_prob[i])])
        print(f"Saved misclassified list -> {fname} ({len(mis_idx)} samples)")

    # Return metrics
    return {"acc": float(acc), "roc_auc": float(roc) if roc is not None else None, "cm": cm.tolist(), "report": report}

def main():
    model, scaler = load_model_and_scaler()
    all_results = {}
    for split, (xpath, ypath) in SPLITS.items():
        if not xpath.exists() or not ypath.exists():
            print(f"[WARN] Missing files for split {split}: {xpath} or {ypath} not found. Skipping.")
            continue
        X = np.load(xpath)
        y = np.load(ypath)
        try:
            res = evaluate_split(split, X, y, model, scaler, save_misclassified=True)
            all_results[split] = res
        except Exception as e:
            print(f"Error evaluating {split}: {e}")

    # Save summary JSON and combined classification reports
    with open(RESULTS_DIR / "evaluation_summary.json", "w") as f:
        json.dump(all_results, f, indent=2)
    # Save text report
    with open(RESULTS_DIR / "classification_report.txt", "w") as f:
        for split, v in all_results.items():
            f.write(f"\n=== {split.upper()} ===\n")
            f.write(v["report"])
            f.write("\n\n")
    print("\nEvaluation finished. Results saved in:", RESULTS_DIR)

if __name__ == "__main__":
    main()
