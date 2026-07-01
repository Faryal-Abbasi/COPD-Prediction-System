"""
Sound Analyzer Service - Analyzes breathing sounds for COPD indicators.
Uses trained DBN model (dbn_best.h5) with StandardScaler for inference.

Feature extraction matches extract_features_to_npy.py exactly:
  - MFCCs only (n_mfcc=50)
  - Padded/truncated to 200 frames
  - Flattened to 1D vector of size 10,000 (50 x 200)
"""
import os
import numpy as np
import joblib
import librosa
import tensorflow as tf
from app.config import settings

# Binary classification
CLASS_LABELS = {
    0: "Normal",
    1: "COPD",
}

# ⚠️ These must match extract_features_to_npy.py exactly
N_MFCC     = 50
MAX_LEN    = 200   # frames
SAMPLE_RATE = None  # None = keep original sample rate, same as training


def extract_features(file_path: str) -> np.ndarray:
    """
    Extract MFCC features identical to training pipeline.

    Steps (mirrors extract_features_to_npy.py):
      1. Load audio with original sample rate (sr=None)
      2. Compute 50 MFCCs -> shape (50, t)
      3. Transpose -> (t, 50)
      4. Pad or truncate to MAX_LEN frames -> (200, 50)
      5. Flatten -> (10000,)
    """
    y, sr = librosa.load(file_path, sr=SAMPLE_RATE, mono=True)

    # Compute MFCCs: shape (n_mfcc, t)
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=N_MFCC)
    mfcc = mfcc.T  # -> (t, n_mfcc)

    # Pad or truncate to MAX_LEN frames
    if mfcc.shape[0] < MAX_LEN:
        pad_width = MAX_LEN - mfcc.shape[0]
        mfcc = np.pad(mfcc, ((0, pad_width), (0, 0)), mode='constant')
    else:
        mfcc = mfcc[:MAX_LEN, :]

    # Flatten -> (10000,)
    return mfcc.flatten().astype(np.float32)


class SoundAnalyzer:
    def __init__(self):
        self.model   = None
        self.scaler  = None
        self._loaded = False

    def _load(self):
        if self._loaded:
            return

        model_path  = settings.SOUND_MODEL_PATH
        scaler_path = settings.SOUND_SCALER_PATH

        if not os.path.exists(model_path):
            raise FileNotFoundError(f"DBN model not found at: {model_path}")
        if not os.path.exists(scaler_path):
            raise FileNotFoundError(f"Scaler not found at: {scaler_path}")

        self.model  = tf.keras.models.load_model(model_path)
        self.scaler = joblib.load(scaler_path)
        self._loaded = True
        print(f"[SoundAnalyzer] Model loaded  -> {model_path}")
        print(f"[SoundAnalyzer] Scaler loaded -> {scaler_path}")
        print(f"[SoundAnalyzer] Expects {self.scaler.n_features_in_} features")

    def analyze(self, file_path: str) -> dict:
        """
        Analyze a breathing sound file using the trained DBN model.

        Returns:
            predicted_class   (int)   0 = Normal, 1 = COPD
            label             (str)   "Normal" or "COPD"
            confidence        (float) 0-100, confidence in predicted class
            is_abnormal       (bool)  True if COPD detected
            abnormality_score (float) COPD class probability x 100
            probabilities     (dict)  {"Normal": %, "COPD": %}
        """
        self._load()

        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Audio file not found: {file_path}")

        # Extract features (10,000-dim vector)
        features = extract_features(file_path)

        # Validate dimension against scaler
        expected_dim = self.scaler.n_features_in_
        if features.shape[0] != expected_dim:
            raise ValueError(
                f"Feature dimension mismatch: got {features.shape[0]}, "
                f"expected {expected_dim}. "
                f"Check N_MFCC ({N_MFCC}) and MAX_LEN ({MAX_LEN}) match training."
            )

        # Scale and predict
        X     = self.scaler.transform(features.reshape(1, -1))
        proba = self.model.predict(X, verbose=0)[0]  # shape (2,)

        predicted_idx     = int(np.argmax(proba))
        confidence        = float(proba[predicted_idx]) * 100.0
        label             = CLASS_LABELS[predicted_idx]
        is_abnormal       = predicted_idx == 1
        abnormality_score = float(proba[1]) * 100.0  # COPD probability

        probabilities = {
            CLASS_LABELS[i]: round(float(p) * 100, 2)
            for i, p in enumerate(proba)
        }

        return {
            "predicted_class":   predicted_idx,
            "label":             label,
            "confidence":        round(confidence, 2),
            "is_abnormal":       is_abnormal,
            "abnormality_score": round(abnormality_score, 2),
            "probabilities":     probabilities,
        }


# Singleton — imported by route
sound_analyzer = SoundAnalyzer()