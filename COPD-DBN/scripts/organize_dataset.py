# scripts/organize_to_binary.py
"""
Organize respiratory audio into two folders:
  data/copd       -> files for subjects whose diagnosis contains "copd"
  data/noncopd    -> all other subjects (including Healthy/URTI/etc.)

Behavior:
- Handles CSVs with headers or headerless two-column CSVs (subject_id, diagnosis).
- Finds audio files by matching subject id prefix in filenames (e.g., "102_*.wav").
"""

from pathlib import Path
import pandas as pd
import shutil
import sys

# -------- CONFIG: EDIT THESE PATHS IF NEEDED ----------
RAW_DIR = Path(r"D:\BS Computer Science\FYP\Respiratory_Sound_Database\Respiratory_Sound_Database")
CSV_PATH = RAW_DIR / "patient_diagnosis.csv"   # <-- update if your csv name differs
OUT_DIR = Path("data")                         # will create data/copd and data/noncopd
AUDIO_EXT = (".wav", ".WAV", ".flac", ".mp3")  # extensions to match
# -----------------------------------------------------

# create output folders
(OUT_DIR / "copd").mkdir(parents=True, exist_ok=True)
(OUT_DIR / "noncopd").mkdir(parents=True, exist_ok=True)

if not CSV_PATH.exists():
    print(f"ERROR: CSV file not found at: {CSV_PATH}")
    sys.exit(1)
if not RAW_DIR.exists():
    print(f"ERROR: RAW audio directory not found at: {RAW_DIR}")
    sys.exit(1)

# read CSV (try with header, fallback to headerless)
df = pd.read_csv(CSV_PATH)
print("Initial CSV columns detected:", list(df.columns))

# Heuristic: if it looks headerless (first col name numeric-like and two cols), re-read without header
need_reread = False
if df.shape[1] == 2:
    col0 = str(df.columns[0])
    # if column header looks numeric or first 10 values are numeric, treat as headerless
    if col0.isdigit():
        need_reread = True
    else:
        sample0 = df.iloc[:10,0].astype(str).tolist()
        if sum(1 for v in sample0 if v.strip().isdigit()) >= 7:
            need_reread = True

if need_reread:
    df = pd.read_csv(CSV_PATH, header=None)
    df = df.iloc[:, :2]  # keep first two columns if more present
    df.columns = ["subject_id", "diagnosis"]
else:
    # Try to find reasonable column names
    col_candidates = {c.lower(): c for c in df.columns}
    # attempt to rename common headers if present
    if "diagnosis" not in (name.lower() for name in df.columns):
        for c in df.columns:
            if any(k in c.lower() for k in ["diagnos","label","disease","status","class"]):
                df = df.rename(columns={c: "diagnosis"})
                break
    if "subject_id" not in (name.lower() for name in df.columns):
        for c in df.columns:
            if any(k in c.lower() for k in ["subject","patient","id"]):
                df = df.rename(columns={c: "subject_id"})
                break
    # fallback: if still no subject_id and there are exactly two columns, assume first=subject_id, second=diagnosis
    if "subject_id" not in df.columns and "diagnosis" not in df.columns and df.shape[1] == 2:
        df.columns = ["subject_id", "diagnosis"]

# Final check
if "subject_id" not in df.columns or "diagnosis" not in df.columns:
    print("Unable to locate subject_id and/or diagnosis columns automatically.")
    print("CSV head (first 20 rows):")
    print(pd.read_csv(CSV_PATH).head(20).to_string())
    sys.exit(1)

print("Using columns:", df.columns.tolist())
print("Sample rows:\n", df.head(10).to_string())

# Map diagnosis -> 'copd' if diagnosis contains 'copd' (case-insensitive), else 'noncopd'
def map_to_binary(diagnosis_value):
    if pd.isna(diagnosis_value):
        return None
    s = str(diagnosis_value).lower()
    if "copd" in s:
        return "copd"
    # treat everything else as noncopd (includes Healthy, URTI, Asthma, LRTI, etc.)
    return "noncopd"

missing_subjects = []
copied_counts = {"copd": 0, "noncopd": 0, "skipped": 0}
unique_copied = set()

# Iterate rows and find matching audio files by subject id
for idx, row in df.iterrows():
    subj = str(row["subject_id"]).strip()
    diag = row["diagnosis"]
    mapped = map_to_binary(diag)
    if mapped is None:
        copied_counts["skipped"] += 1
        print(f"Skipping subject {subj}: empty/ambiguous diagnosis '{diag}'")
        continue

    # Search for files that begin with subject id (e.g., '102_') or contain it as token
    matches = []
    # fast check: RAW_DIR/*.wav starting with subj
    for ext in AUDIO_EXT:
        matches.extend(list(RAW_DIR.rglob(f"{subj}*{ext}")))

    # fallback: broader match if none found
    if not matches:
        for f in RAW_DIR.rglob("*"):
            if f.is_file() and f.suffix.lower() in AUDIO_EXT:
                name = f.name
                if f"{subj}_" in name or f"_{subj}_" in name or name.startswith(subj):
                    matches.append(f)

    if not matches:
        missing_subjects.append(subj)
        continue

    # copy each matched file to the corresponding output folder
    for src in matches:
        dst = OUT_DIR / mapped / src.name
        if dst.exists():
            copied_counts["skipped"] += 1
            continue
        shutil.copy(src, dst)
        copied_counts[mapped] += 1
        unique_copied.add(src.name)

# Print summary
print("\n=== DONE ===")
print("Copied files to data/copd     :", copied_counts["copd"])
print("Copied files to data/noncopd  :", copied_counts["noncopd"])
print("Skipped (existing/ambiguous)  :", copied_counts["skipped"])
print("Unique audio files copied     :", len(unique_copied))
print("Subjects with NO audio found  :", len(missing_subjects))
if missing_subjects:
    print("Example missing subject IDs (first 30):", missing_subjects[:30])
    print("If many missing, ensure filenames in RAW_DIR include subject ids (e.g., '102_...wav')")
