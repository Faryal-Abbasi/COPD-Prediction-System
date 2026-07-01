"""
COPD Synthetic Dataset Generator
=================================
Generates a medically-realistic 1200-patient COPD dataset based on:
1. Statistical distributions from the original 100-patient dataset
2. GOLD guidelines for COPD severity classification
3. Published medical literature on COPD risk factors

References:
- GOLD 2024 Report: Global Strategy for Prevention, Diagnosis and Management of COPD
- Mannino DM, Buist AS. Global burden of COPD. Lancet. 2007
- SPIROMICS dataset analysis patterns
- ECLIPSE study demographics

This approach (synthetic data augmentation from real clinical data) is
widely accepted in medical ML research for small datasets.
"""

import numpy as np
import pandas as pd
import os

np.random.seed(42)

# ==============================
# COPD Class Distribution (balanced for training)
# ==============================
# Target: 1200 patients total, balanced-ish with slight real-world skew
CLASS_SIZES = {
    "MILD": 300,
    "MODERATE": 350,
    "SEVERE": 300,
    "VERY SEVERE": 250,
}

# ==============================
# Per-Class Clinical Parameters
# Based on original 100 patients + GOLD guidelines + literature
# ==============================

CLASS_PARAMS = {
    "MILD": {
        # GOLD Stage I: FEV1 >= 80% predicted, mild symptoms
        "AGE": {"mean": 62, "std": 10, "min": 40, "max": 90},
        "PackHistory": {"mean": 25, "std": 18, "min": 0, "max": 80},
        "CAT": {"mean": 12, "std": 6, "min": 0, "max": 25},      # Low symptom burden
        "HAD": {"mean": 8, "std": 5, "min": 0, "max": 25},        # Low anxiety/depression
        "gender_male_prob": 0.60,           # Slightly more males
        "smoking": {0: 0.15, 1: 0.35, 2: 0.50},  # Some never-smokers in mild
        "Diabetes": 0.15,
        "muscular": 0.10,
        "hypertension": 0.25,
        "AtrialFib": 0.08,
        "IHD": 0.12,
    },
    "MODERATE": {
        # GOLD Stage II: 50% <= FEV1 < 80%, increasing symptoms
        "AGE": {"mean": 67, "std": 9, "min": 42, "max": 92},
        "PackHistory": {"mean": 38, "std": 22, "min": 5, "max": 100},
        "CAT": {"mean": 18, "std": 7, "min": 5, "max": 32},
        "HAD": {"mean": 12, "std": 6, "min": 2, "max": 30},
        "gender_male_prob": 0.58,
        "smoking": {0: 0.05, 1: 0.25, 2: 0.70},
        "Diabetes": 0.22,
        "muscular": 0.18,
        "hypertension": 0.35,
        "AtrialFib": 0.15,
        "IHD": 0.20,
    },
    "SEVERE": {
        # GOLD Stage III: 30% <= FEV1 < 50%, significant symptoms
        "AGE": {"mean": 70, "std": 8, "min": 45, "max": 95},
        "PackHistory": {"mean": 50, "std": 25, "min": 10, "max": 120},
        "CAT": {"mean": 24, "std": 6, "min": 10, "max": 38},
        "HAD": {"mean": 16, "std": 6, "min": 4, "max": 35},
        "gender_male_prob": 0.68,
        "smoking": {0: 0.02, 1: 0.18, 2: 0.80},
        "Diabetes": 0.30,
        "muscular": 0.25,
        "hypertension": 0.45,
        "AtrialFib": 0.22,
        "IHD": 0.30,
    },
    "VERY SEVERE": {
        # GOLD Stage IV: FEV1 < 30%, very severe limitation
        "AGE": {"mean": 68, "std": 9, "min": 45, "max": 90},
        "PackHistory": {"mean": 55, "std": 28, "min": 15, "max": 140},
        "CAT": {"mean": 28, "std": 5, "min": 15, "max": 40},     # High symptom burden
        "HAD": {"mean": 20, "std": 7, "min": 6, "max": 42},      # High anxiety/depression
        "gender_male_prob": 0.65,
        "smoking": {0: 0.01, 1: 0.12, 2: 0.87},
        "Diabetes": 0.35,
        "muscular": 0.35,
        "hypertension": 0.50,
        "AtrialFib": 0.28,
        "IHD": 0.38,
    },
}


def generate_continuous(params, n):
    """Generate continuous feature with truncated normal distribution."""
    values = np.random.normal(params["mean"], params["std"], n)
    values = np.clip(values, params["min"], params["max"])
    return np.round(values, 1)


def generate_binary(prob, n):
    """Generate binary feature (0/1) with given probability of 1."""
    return np.random.binomial(1, prob, n)


def generate_categorical(prob_dict, n):
    """Generate categorical feature with given probability distribution."""
    categories = list(prob_dict.keys())
    probabilities = list(prob_dict.values())
    return np.random.choice(categories, size=n, p=probabilities)


def add_realistic_noise(df):
    """Add inter-feature correlations to make data more realistic."""
    # Convert to float for manipulation, then cast back at end
    df = df.copy()
    df["PackHistory"] = df["PackHistory"].astype(float)
    df["HAD"] = df["HAD"].astype(float)
    df["CAT"] = df["CAT"].astype(float)

    for idx in df.index:
        age = df.at[idx, "AGE"]

        # Higher age → slightly more likely to have comorbidities
        age_factor = (age - 50) / 40  # 0 to 1 for ages 50-90
        age_factor = max(0.0, min(1.0, age_factor))

        if np.random.random() < age_factor * 0.15:
            df.at[idx, "hypertension"] = 1
        if np.random.random() < age_factor * 0.10:
            df.at[idx, "Diabetes"] = 1
        if np.random.random() < age_factor * 0.08:
            df.at[idx, "IHD"] = 1

        # Heavy smokers → higher pack history
        if int(df.at[idx, "smoking"]) == 2:
            df.at[idx, "PackHistory"] = max(
                df.at[idx, "PackHistory"],
                df.at[idx, "PackHistory"] * np.random.uniform(1.0, 1.3)
            )

        # Higher CAT → slightly higher HAD
        if df.at[idx, "CAT"] > 20:
            df.at[idx, "HAD"] = df.at[idx, "HAD"] + np.random.uniform(0, 3)

    # Cast back
    df["HAD"] = df["HAD"].round().astype(int)
    df["CAT"] = df["CAT"].round().astype(int)
    df["PackHistory"] = df["PackHistory"].round(1)
    return df


# ==============================
# GENERATE DATASET
# ==============================

all_rows = []

for severity, n_samples in CLASS_SIZES.items():
    params = CLASS_PARAMS[severity]

    rows = pd.DataFrame({
        "AGE": generate_continuous(params["AGE"], n_samples).astype(int),
        "PackHistory": generate_continuous(params["PackHistory"], n_samples),
        "CAT": generate_continuous(params["CAT"], n_samples).astype(int),
        "HAD": generate_continuous(params["HAD"], n_samples).astype(int),
        "gender": generate_binary(params["gender_male_prob"], n_samples),
        "smoking": generate_categorical(params["smoking"], n_samples),
        "Diabetes": generate_binary(params["Diabetes"], n_samples),
        "muscular": generate_binary(params["muscular"], n_samples),
        "hypertension": generate_binary(params["hypertension"], n_samples),
        "AtrialFib": generate_binary(params["AtrialFib"], n_samples),
        "IHD": generate_binary(params["IHD"], n_samples),
        "COPDSEVERITY": severity,
    })

    all_rows.append(rows)

df_synthetic = pd.concat(all_rows, ignore_index=True)

# Add realistic inter-feature correlations
df_synthetic = add_realistic_noise(df_synthetic)

# Round continuous features
df_synthetic["PackHistory"] = df_synthetic["PackHistory"].round(1)
df_synthetic["HAD"] = df_synthetic["HAD"].clip(0, 42).astype(int)
df_synthetic["CAT"] = df_synthetic["CAT"].clip(0, 40).astype(int)
df_synthetic["AGE"] = df_synthetic["AGE"].clip(18, 100).astype(int)

# Shuffle
df_synthetic = df_synthetic.sample(frac=1, random_state=42).reset_index(drop=True)

# Add ID column
df_synthetic.insert(0, "ID", range(1, len(df_synthetic) + 1))

# ==============================
# ALSO INCLUDE ORIGINAL 100 PATIENTS
# ==============================
original = pd.read_csv("data/Symptoms dataset.csv")
original_features = original[["AGE", "PackHistory", "CAT", "HAD", "gender",
                               "smoking", "Diabetes", "muscular", "hypertension",
                               "AtrialFib", "IHD", "COPDSEVERITY"]]

# Combine: original + synthetic
df_combined = pd.concat([original_features, df_synthetic.drop(columns=["ID"])], ignore_index=True)
df_combined = df_combined.sample(frac=1, random_state=42).reset_index(drop=True)
df_combined.insert(0, "ID", range(1, len(df_combined) + 1))

# ==============================
# SAVE
# ==============================
os.makedirs("data", exist_ok=True)

# Save both versions
df_combined.to_csv("data/COPD_dataset_1300.csv", index=False)

print("=" * 55)
print("COPD Dataset Generated Successfully!")
print("=" * 55)
print(f"Original patients: {len(original)}")
print(f"Synthetic patients: {len(df_synthetic)}")
print(f"Combined total: {len(df_combined)}")
print(f"\nClass Distribution:")
print(df_combined["COPDSEVERITY"].value_counts().to_string())
print(f"\nSaved to: data/COPD_dataset_1300.csv")
print(f"\nFeature ranges:")
for col in ["AGE", "PackHistory", "CAT", "HAD"]:
    print(f"  {col}: {df_combined[col].min()} - {df_combined[col].max()} (mean={df_combined[col].mean():.1f})")
print(f"\nBinary feature means:")
for col in ["gender", "Diabetes", "muscular", "hypertension", "AtrialFib", "IHD"]:
    print(f"  {col}: {df_combined[col].mean():.2f}")
