import os
import shutil
from sklearn.model_selection import train_test_split

# -----------------------------
# Paths
# -----------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
balanced_copd_dir = os.path.join(BASE_DIR, '..', 'data_balanced', 'copd')
balanced_noncopd_dir = os.path.join(BASE_DIR, '..', 'data_balanced', 'noncopd')

output_dir = os.path.join(BASE_DIR, '..', 'data_final')
train_dir = os.path.join(output_dir, 'train')
val_dir = os.path.join(output_dir, 'val')
test_dir = os.path.join(output_dir, 'test')

# -----------------------------
# Create all folders reliably
# -----------------------------
for folder in [train_dir, val_dir, test_dir]:
    for sub in ['copd', 'noncopd']:
        path = os.path.join(folder, sub)
        os.makedirs(path, exist_ok=True)

print("Folders created successfully!")

# -----------------------------
# Function to split and copy files
# -----------------------------
def split_train_val_test(src_dir, train_subdir, val_subdir, test_subdir, train_size=0.7, val_size=0.15, test_size=0.15):
    files = os.listdir(src_dir)
    assert abs(train_size + val_size + test_size - 1.0) < 1e-6, "Splits must sum to 1.0"

    # Split train and temp (val+test)
    train_files, temp_files = train_test_split(files, train_size=train_size, random_state=42)
    # Split temp into val and test
    relative_val_size = val_size / (val_size + test_size)
    val_files, test_files = train_test_split(temp_files, train_size=relative_val_size, random_state=42)

    # Copy files
    for f in train_files:
        shutil.copy(os.path.join(src_dir, f), os.path.join(train_subdir, f))
    for f in val_files:
        shutil.copy(os.path.join(src_dir, f), os.path.join(val_subdir, f))
    for f in test_files:
        shutil.copy(os.path.join(src_dir, f), os.path.join(test_subdir, f))

    print(f"{len(train_files)} -> {train_subdir}")
    print(f"{len(val_files)} -> {val_subdir}")
    print(f"{len(test_files)} -> {test_subdir}")

# -----------------------------
# Split COPD
# -----------------------------
split_train_val_test(
    balanced_copd_dir,
    os.path.join(train_dir, 'copd'),
    os.path.join(val_dir, 'copd'),
    os.path.join(test_dir, 'copd')
)

# -----------------------------
# Split nonCOPD
# -----------------------------
split_train_val_test(
    balanced_noncopd_dir,
    os.path.join(train_dir, 'noncopd'),
    os.path.join(val_dir, 'noncopd'),
    os.path.join(test_dir, 'noncopd')
)

print("Train-Validation-Test split completed successfully!")
