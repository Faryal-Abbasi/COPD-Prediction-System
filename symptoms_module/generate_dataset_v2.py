"""
COPD Synthetic Dataset Generator V2 — Improved Class Separation
================================================================
Better class separation based on GOLD clinical guidelines:
- MILD: Low CAT, low pack-history, younger, fewer comorbidities
- MODERATE: Medium CAT, medium pack-history
- SEVERE: High CAT, high pack-history, more comorbidities  
- VERY SEVERE: Very high CAT, highest pack-history, most comorbidities

Key improvements:
- CAT & HAD scores are the strongest discriminators (as per GOLD)
- PackHistory strongly correlates with severity
- Comorbidities increase significantly with severity
- Less overlap in continuous features between classes
"""

import numpy as np
import pandas as pd
import os

np.random.seed(42)

CLASS_SIZES = {
    "MILD": 320,
    "MODERATE": 350,
    "SEVERE": 300,
    "VERY SEVERE": 260,
}

# Better-separated clinical profiles
CLASS_PARAMS = {
    "MILD": {
        # GOLD I: Minimal symptoms, early stage
        "AGE": {"mean": 58, "std": 9, "min": 40, "max": 85},
        "PackHistory": {"mean": 18, "std": 12, "min": 0, "max": 45},
        "CAT": {"mean": 8, "std": 4, "min": 0, "max": 18},
        "HAD": {"mean": 6, "std": 4, "min": 0, "max": 16},
        "gender_male_prob": 0.58,
        "smoking": {0: 0.20, 1: 0.40, 2: 0.40},
        "Diabetes": 0.10,
        "muscular": 0.08,
        "hypertension": 0.20,
        "AtrialFib": 0.05,
        "IHD": 0.08,
    },
    "MODERATE": {
        # GOLD II: Noticeable symptoms
        "AGE": {"mean": 65, "std": 8, "min": 44, "max": 88},
        "PackHistory": {"mean": 35, "std": 15, "min": 10, "max": 70},
        "CAT": {"mean": 17, "std": 5, "min": 8, "max": 28},
        "HAD": {"mean": 12, "std": 5, "min": 3, "max": 24},
        "gender_male_prob": 0.60,
        "smoking": {0: 0.05, 1: 0.30, 2: 0.65},
        "Diabetes": 0.20,
        "muscular": 0.15,
        "hypertension": 0.32,
        "AtrialFib": 0.12,
        "IHD": 0.18,
    },
    "SEVERE": {
        # GOLD III: Significant limitation
        "AGE": {"mean": 70, "std": 7, "min": 48, "max": 92},
        "PackHistory": {"mean": 52, "std": 18, "min": 20, "max": 110},
        "CAT": {"mean": 26, "std": 5, "min": 16, "max": 36},
        "HAD": {"mean": 19, "std": 5, "min": 8, "max": 34},
        "gender_male_prob": 0.70,
        "smoking": {0: 0.02, 1: 0.15, 2: 0.83},
        "Diabetes": 0.32,
        "muscular": 0.28,
        "hypertension": 0.48,
        "AtrialFib": 0.22,
        "IHD": 0.30,
    },
    "VERY SEVERE": {
        # GOLD IV: Life-threatening, very high symptom burden
        "AGE": {"mean": 72, "std": 7, "min": 50, "max": 95},
        "PackHistory": {"mean": 65, "std": 20, "min": 30, "max": 140},
        "CAT": {"mean": 33, "std": 4, "min": 24, "max": 40},
        "HAD": {"mean": 26, "std": 6, "min": 14, "max": 42},
        "gender_male_prob": 0.67,
        "smoking": {0: 0.01, 1: 0.09, 2: 0.90},
        "Diabetes": 0.38,
        "muscular": 0.38,
        "hypertension": 0.55,
        "AtrialFib": 0.30,
        "IHD": 0.40,
    },
}


def generate_dataset():
    all_rows = []

    for severity, n_samples in CLASS_SIZES.items():
        params = CLASS_PARAMS[severity]

        age = np.random.normal(params["AGE"]["mean"], params["AGE"]["std"], n_samples)
        age = np.clip(age, params["AGE"]["min"], params["AGE"]["max"]).astype(int)

        pack = np.random.normal(params["PackHistory"]["mean"], params["PackHistory"]["std"], n_samples)
        pack = np.clip(pack, params["PackHistory"]["min"], params["PackHistory"]["max"]).round(1)

        cat = np.random.normal(params["CAT"]["mean"], params["CAT"]["std"], n_samples)
        cat = np.clip(cat, params["CAT"]["min"], params["CAT"]["max"]).astype(int)

        had = np.random.normal(params["HAD"]["mean"], params["HAD"]["std"], n_samples)
        had = np.clip(had, params["HAD"]["min"], params["HAD"]["max"]).astype(int)

        gender = np.random.binomial(1, params["gender_male_prob"], n_samples)

        smk_cats = list(params["smoking"].keys())
        smk_probs = list(params["smoking"].values())
        smoking = np.random.choice(smk_cats, size=n_samples, p=smk_probs)

        diabetes = np.random.binomial(1, params["Diabetes"], n_samples)
        muscular = np.random.binomial(1, params["muscular"], n_samples)
        hypertension = np.random.binomial(1, params["hypertension"], n_samples)
        atrial_fib = np.random.binomial(1, params["AtrialFib"], n_samples)
        ihd = np.random.binomial(1, params["IHD"], n_samples)

        rows = pd.DataFrame({
            "AGE": age,
            "PackHistory": pack,
            "CAT": cat,
            "HAD": had,
            "gender": gender,
            "smoking": smoking,
            "Diabetes": diabetes,
            "muscular": muscular,
            "hypertension": hypertension,
            "AtrialFib": atrial_fib,
            "IHD": ihd,
            "COPDSEVERITY": severity,
        })
        all_rows.append(rows)

    df = pd.concat(all_rows, ignore_index=True)

    # Add inter-feature correlations
    pack_col = df["PackHistory"].astype(float).values.copy()
    had_col = df["HAD"].astype(float).values.copy()
    cat_col = df["CAT"].astype(float).values.copy()

    for i in range(len(df)):
        age_val = df.at[i, "AGE"]
        age_factor = max(0.0, (age_val - 50) / 40.0)

        # Older → more comorbidities
        if np.random.random() < age_factor * 0.12:
            df.at[i, "hypertension"] = 1
        if np.random.random() < age_factor * 0.08:
            df.at[i, "Diabetes"] = 1

        # Current smokers → boost pack history slightly
        if int(df.at[i, "smoking"]) == 2:
            pack_col[i] *= np.random.uniform(1.0, 1.2)

        # Higher CAT → slightly bump HAD (correlation)
        if cat_col[i] > 20:
            had_col[i] += np.random.uniform(0, 2)

    df["PackHistory"] = np.clip(pack_col, 0, 150).round(1)
    df["HAD"] = np.clip(had_col, 0, 42).astype(int)

    # Shuffle
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)
    df.insert(0, "ID", range(1, len(df) + 1))

    return df


# Generate and save
df = generate_dataset()
os.makedirs("data", exist_ok=True)
df.to_csv("data/COPD_dataset_1300.csv", index=False)

print("=" * 55)
print("COPD Dataset V2 Generated!")
print("=" * 55)
print(f"Total: {len(df)} patients")
print(f"\nClass Distribution:")
print(df["COPDSEVERITY"].value_counts().to_string())
print(f"\nFeature Distributions per Class:")
for sev in ["MILD", "MODERATE", "SEVERE", "VERY SEVERE"]:
    sub = df[df["COPDSEVERITY"] == sev]
    print(f"\n  {sev} (n={len(sub)}):")
    print(f"    CAT: {sub['CAT'].mean():.1f} ± {sub['CAT'].std():.1f}")
    print(f"    HAD: {sub['HAD'].mean():.1f} ± {sub['HAD'].std():.1f}")
    print(f"    Pack: {sub['PackHistory'].mean():.1f} ± {sub['PackHistory'].std():.1f}")
    print(f"    Age: {sub['AGE'].mean():.1f} ± {sub['AGE'].std():.1f}")
