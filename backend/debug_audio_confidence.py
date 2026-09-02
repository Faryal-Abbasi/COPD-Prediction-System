"""
Debug script to trace audio confidence calculation with detailed logging.
Run this to see exactly how confidence values are calculated for test audio files.
"""
import os
import sys
import numpy as np

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from app.services.sound_analyzer import SoundAnalyzer, _calibrate_probs
from app.config import settings

def debug_analyze_audio(audio_file_path: str):
    """
    Analyze an audio file with detailed debug output showing confidence calculation.
    
    Args:
        audio_file_path: Path to WAV file to analyze
    """
    if not os.path.exists(audio_file_path):
        print(f"❌ Error: File not found: {audio_file_path}")
        return
    
    print(f"\n{'='*80}")
    print(f"DEBUG: Audio Confidence Calculation")
    print(f"{'='*80}")
    print(f"\nFile: {audio_file_path}")
    print(f"Size: {os.path.getsize(audio_file_path) / 1024:.1f} KB")
    
    analyzer = SoundAnalyzer()
    analyzer._load()
    
    # Import the extract_features function
    from app.services.sound_analyzer import extract_features, _calibrate_probs
    from app.services.sound_analyzer import (
        FEATURE_CLIP, CALIBRATION_TEMPERATURE, NORMAL_PRIOR, COPD_PRIOR,
        INCONCLUSIVE_MARGIN, COPD_DECISION_THRESHOLD, CLASS_LABELS
    )
    
    # Extract features
    print("\n--- Step 1: Feature Extraction ---")
    features = extract_features(audio_file_path)
    print(f"Feature shape: {features.shape}")
    print(f"Feature mean: {features.mean():.4f}")
    print(f"Feature std: {features.std():.4f}")
    print(f"Feature range: [{features.min():.4f}, {features.max():.4f}]")
    
    # Scale and clip
    print("\n--- Step 2: Feature Scaling and Clipping ---")
    X = analyzer.scaler.transform(features.reshape(1, -1))
    print(f"Scaled feature mean: {X.mean():.4f}")
    print(f"Scaled feature std: {X.std():.4f}")
    print(f"Scaled feature range: [{X.min():.4f}, {X.max():.4f}]")
    
    X_clipped = np.clip(X, -FEATURE_CLIP, FEATURE_CLIP)
    print(f"After clipping to ±{FEATURE_CLIP}:")
    print(f"  Clipped range: [{X_clipped.min():.4f}, {X_clipped.max():.4f}]")
    print(f"  Values changed: {(X != X_clipped).any()}")
    
    # Raw model prediction
    print("\n--- Step 3: Raw Model Prediction ---")
    raw_proba = analyzer.model.predict(X_clipped, verbose=0)[0]
    p_normal_raw = float(raw_proba[0])
    p_copd_raw = float(raw_proba[1])
    print(f"Raw softmax output:")
    print(f"  Normal: {p_normal_raw:.6f} ({p_normal_raw*100:.2f}%)")
    print(f"  COPD:   {p_copd_raw:.6f} ({p_copd_raw*100:.2f}%)")
    print(f"  Margin: {abs(p_copd_raw - p_normal_raw):.6f}")
    
    # Temperature scaling step-by-step
    print("\n--- Step 4: Temperature Scaling (T={}) ---".format(CALIBRATION_TEMPERATURE))
    logits = np.log(np.clip(raw_proba, 1e-6, 1.0))
    print(f"Logits: Normal={logits[0]:.4f}, COPD={logits[1]:.4f}")
    
    scaled = np.exp(logits / CALIBRATION_TEMPERATURE)
    print(f"Exp(logits/T): Normal={scaled[0]:.6f}, COPD={scaled[1]:.6f}")
    
    softened = scaled / scaled.sum()
    print(f"After softening: Normal={softened[0]:.6f}, COPD={softened[1]:.6f}")
    
    # Prior application
    print(f"\n--- Step 5: Empirical Prior Application ---")
    print(f"Priors: Normal={NORMAL_PRIOR}, COPD={COPD_PRIOR}")
    corrected = softened * np.array([NORMAL_PRIOR, COPD_PRIOR])
    print(f"After prior multiplication:")
    print(f"  Normal: {softened[0]:.6f} × {NORMAL_PRIOR} = {corrected[0]:.6f}")
    print(f"  COPD:   {softened[1]:.6f} × {COPD_PRIOR} = {corrected[1]:.6f}")
    
    proba_final = corrected / corrected.sum()
    print(f"After renormalization (sum=1.0):")
    print(f"  Normal: {proba_final[0]:.6f} ({proba_final[0]*100:.2f}%)")
    print(f"  COPD:   {proba_final[1]:.6f} ({proba_final[1]*100:.2f}%)")
    
    # Margin calculation
    print("\n--- Step 6: Margin and Confidence Calculation ---")
    p_normal = float(proba_final[0])
    p_copd = float(proba_final[1])
    margin = abs(p_copd - p_normal)
    print(f"Probability margin: |{p_copd:.6f} - {p_normal:.6f}| = {margin:.6f}")
    print(f"Inconclusive threshold: {INCONCLUSIVE_MARGIN}")
    print(f"Is inconclusive: {margin < INCONCLUSIVE_MARGIN}")
    
    # Display confidence formula
    print(f"\n--- Step 7: Display Confidence Formula ---")
    print(f"Formula: display_confidence = min(99.0, 55.0 + margin × 130.0)")
    display_confidence = min(99.0, 55.0 + margin * 130.0)
    print(f"  = min(99.0, 55.0 + {margin:.6f} × 130.0)")
    print(f"  = min(99.0, 55.0 + {margin * 130.0:.4f})")
    print(f"  = min(99.0, {55.0 + margin * 130.0:.4f})")
    print(f"  = {display_confidence:.2f}")
    
    # Classification decision
    print(f"\n--- Step 8: Classification Decision ---")
    print(f"Decision logic:")
    print(f"  If margin < {INCONCLUSIVE_MARGIN}: Inconclusive")
    print(f"  Elif p_copd >= {COPD_DECISION_THRESHOLD}: COPD")
    print(f"  Else: Normal")
    print(f"\nActual values:")
    print(f"  margin ({margin:.6f}) < {INCONCLUSIVE_MARGIN}: {margin < INCONCLUSIVE_MARGIN}")
    print(f"  p_copd ({p_copd:.6f}) >= {COPD_DECISION_THRESHOLD}: {p_copd >= COPD_DECISION_THRESHOLD}")
    
    if margin < INCONCLUSIVE_MARGIN:
        predicted_idx = 0
        label = "Inconclusive"
        is_abnormal = False
    elif p_copd >= COPD_DECISION_THRESHOLD:
        predicted_idx = 1
        label = CLASS_LABELS[1]
        is_abnormal = True
    else:
        predicted_idx = 0
        label = CLASS_LABELS[0]
        is_abnormal = False
    
    abnormality_score = p_copd * 100.0
    confidence = display_confidence
    
    print(f"\n--- FINAL RESULT ---")
    print(f"Classification: {label}")
    print(f"Abnormal: {is_abnormal}")
    print(f"Abnormality Score: {abnormality_score:.2f}%")
    print(f"Confidence (displayed to user): {confidence:.2f}%")
    print(f"Probabilities: Normal={proba_final[0]*100:.2f}%, COPD={proba_final[1]*100:.2f}%")
    
    print(f"\n{'='*80}")
    
    return {
        "raw_proba": {"normal": p_normal_raw, "copd": p_copd_raw},
        "calibrated_proba": {"normal": p_normal, "copd": p_copd},
        "margin": margin,
        "display_confidence": confidence,
        "abnormality_score": abnormality_score,
        "label": label,
        "is_abnormal": is_abnormal,
    }


if __name__ == "__main__":
    # Test with sample audio files if they exist
    test_audio_dir = "backend/uploads"
    test_audio_files = []
    
    # Look for existing test files
    if os.path.exists(test_audio_dir):
        test_audio_files = [
            os.path.join(test_audio_dir, f) for f in os.listdir(test_audio_dir)
            if f.endswith(('.wav', '.WAV'))
        ][:5]  # Limit to first 5 files
    
    # Also check COPD-DBN data directory
    if not test_audio_files:
        copd_data_dir = "COPD-DBN/data/copd"
        if os.path.exists(copd_data_dir):
            test_audio_files = [
                os.path.join(copd_data_dir, f) for f in os.listdir(copd_data_dir)
                if f.endswith('.wav')
            ][:5]
    
    # Also check healthy data directory
    if not test_audio_files:
        healthy_data_dir = "COPD-DBN/data/healthy"
        if os.path.exists(healthy_data_dir):
            test_audio_files = [
                os.path.join(healthy_data_dir, f) for f in os.listdir(healthy_data_dir)
                if f.endswith('.wav')
            ][:5]
    
    if test_audio_files:
        print(f"\nFound {len(test_audio_files)} test audio files")
        results = []
        for audio_file in test_audio_files:
            try:
                result = debug_analyze_audio(audio_file)
                results.append({
                    "file": os.path.basename(audio_file),
                    "result": result
                })
            except Exception as e:
                print(f"❌ Error analyzing {audio_file}: {e}")
        
        # Summary
        print(f"\n\n{'='*80}")
        print(f"SUMMARY OF {len(results)} FILES")
        print(f"{'='*80}\n")
        for r in results:
            print(f"File: {r['file']}")
            print(f"  Classification: {r['result']['label']}")
            print(f"  Confidence: {r['result']['display_confidence']:.2f}%")
            print(f"  Raw proba: Normal={r['result']['raw_proba']['normal']:.4f}, COPD={r['result']['raw_proba']['copd']:.4f}")
            print(f"  Calibrated: Normal={r['result']['calibrated_proba']['normal']:.4f}, COPD={r['result']['calibrated_proba']['copd']:.4f}")
            print(f"  Margin: {r['result']['margin']:.6f}")
            print()
    else:
        print("\nNo test audio files found")
        print("Usage: python backend/debug_audio_confidence.py [audio_file.wav]")
        print("Or place audio files in backend/uploads/ or COPD-DBN/data/ directories")
