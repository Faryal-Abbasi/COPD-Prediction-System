# scripts/extract_features_to_npy.py
"""
Extract MFCC features from audio files and save as .npy arrays.

Expecting folder structure (project root):
    data_final/
        train/
            copd/
            noncopd/
        val/
            copd/
            noncopd/
        test/
            copd/
            noncopd/

Outputs (in features/):
    X_train.npy, y_train.npy
    X_val.npy,   y_val.npy
    X_test.npy,  y_test.npy
    X.npy, y.npy           (concatenated: train + val + test)
"""

import os
from pathlib import Path
import numpy as np
import traceback
import librosa
import soundfile as sf  # optional but ensures reading many formats
from tqdm import tqdm

# ---------- CONFIG ----------
PROJECT_ROOT = Path(r"D:\BS Computer Science\FYP\COPD-DBN")   
DATA_DIR = PROJECT_ROOT / "data_final"
FEATURES_DIR = PROJECT_ROOT / "features"

# MFCC params (you asked for 50 start)
N_MFCC = 50
MAX_LEN = 200         # number of frames (time steps). Adjust if you want longer/shorter
SAMPLE_RATE = None    # None = preserve original sr (librosa.load will use file sr)
EPS = 1e-8

# class mapping (folder name -> label)
CLASS_MAP = {
    "noncopd": 0,
    "copd": 1
}

# Splits to process
SPLITS = ["train", "val", "test"]

# Make features folder
FEATURES_DIR.mkdir(parents=True, exist_ok=True)

# ---------- FUNCTIONS ----------
def extract_mfcc_from_file(path: Path, n_mfcc=N_MFCC, max_len=MAX_LEN, sr=SAMPLE_RATE):
    """
    Load audio, compute MFCC, pad/truncate to max_len frames, return flattened vector (1D).
    Returns None on error.
    """
    try:
        # librosa.load will resample if sr is set; sr=None keeps original sample rate
        y, sr_actual = librosa.load(str(path), sr=sr, mono=True)
        # compute mfcc: shape (n_mfcc, t)
        mfcc = librosa.feature.mfcc(y=y, sr=sr_actual, n_mfcc=n_mfcc)
        mfcc = mfcc.T  # now (t, n_mfcc)
        # pad or truncate
        if mfcc.shape[0] < max_len:
            pad_width = max_len - mfcc.shape[0]
            mfcc = np.pad(mfcc, ((0, pad_width), (0, 0)), mode='constant')
        else:
            mfcc = mfcc[:max_len, :]
        # flatten to 1D: length = n_mfcc * max_len
        return mfcc.flatten().astype(np.float32)
    except Exception as e:
        print(f"  [ERROR] {path} -> {e}")
        # optionally print traceback for debugging
        # traceback.print_exc()
        return None

def process_split(split_name):
    """
    Walks DATA_DIR/split_name/*class*/ and extracts mfccs and labels.
    Returns (X_array, y_array)
    """
    split_dir = DATA_DIR / split_name
    if not split_dir.exists():
        print(f"[WARN] Split folder not found: {split_dir}  (skipping)")
        return None, None

    X_list = []
    y_list = []
    total_files = 0
    for cls_name, label in CLASS_MAP.items():
        cls_folder = split_dir / cls_name
        if not cls_folder.exists():
            print(f"  [WARN] Class folder not found: {cls_folder} (skipping this class)")
            continue
        files = sorted([p for p in cls_folder.iterdir() if p.is_file()])
        print(f"  Found {len(files)} files in {split_name}/{cls_name}")
        total_files += len(files)

        for p in tqdm(files, desc=f"{split_name}/{cls_name}", unit="file"):
            feats = extract_mfcc_from_file(p)
            if feats is not None:
                X_list.append(feats)
                y_list.append(label)
            # if None (error), we skip the file

    if len(X_list) == 0:
        print(f"  [WARN] No valid files extracted for split '{split_name}'")
        return None, None

    X = np.vstack(X_list)   # shape (N, n_mfcc*max_len)
    y = np.array(y_list, dtype=np.int32)
    print(f"  {split_name} -> extracted: X={X.shape}, y={y.shape}")
    return X, y

# ---------- MAIN ----------
def main():
    print("=== Feature extraction to .npy (MFCC) ===")
    print(f"Project root: {PROJECT_ROOT}")
    print(f"Data dir: {DATA_DIR}")
    print(f"Features will be saved to: {FEATURES_DIR}")
    print(f"MFCC: n_mfcc={N_MFCC}, max_len={MAX_LEN}\n")

    split_results = {}
    for s in SPLITS:
        Xs, ys = process_split(s)
        if Xs is not None:
            # Save per-split .npy
            np.save(FEATURES_DIR / f"X_{s}.npy", Xs)
            np.save(FEATURES_DIR / f"y_{s}.npy", ys)
            print(f"  Saved: {FEATURES_DIR / f'X_{s}.npy'} and {FEATURES_DIR / f'y_{s}.npy'}\n")
            split_results[s] = (Xs, ys)
        else:
            split_results[s] = (None, None)

    # Concatenate available splits to produce X.npy, y.npy (train + val + test in that order)
    X_parts = []
    y_parts = []
    for s in SPLITS:
        Xs, ys = split_results.get(s, (None, None))
        if Xs is not None:
            X_parts.append(Xs)
            y_parts.append(ys)

    if len(X_parts) == 0:
        print("No features extracted at all. Exiting.")
        return

    X_all = np.concatenate(X_parts, axis=0)
    y_all = np.concatenate(y_parts, axis=0)
    np.save(FEATURES_DIR / "X.npy", X_all)
    np.save(FEATURES_DIR / "y.npy", y_all)
    print(f"Saved combined features: {FEATURES_DIR / 'X.npy'} (shape {X_all.shape})")
    print(f"Saved combined labels:   {FEATURES_DIR / 'y.npy'} (shape {y_all.shape})")

    # quick sanity dumps
    print("\n=== Summary ===")
    for s in SPLITS:
        Xs, ys = split_results.get(s, (None, None))
        if Xs is not None:
            print(f"  {s}: X_{s}.npy -> {Xs.shape}, y_{s}.npy -> {ys.shape}")
        else:
            print(f"  {s}: (no data)")

    print(f"\nCombined: X.npy -> {X_all.shape}, y.npy -> {y_all.shape}")
    print("\nDone. You can now run the DBN training script that expects features/X.npy and features/y.npy")

if __name__ == "__main__":
    main()

