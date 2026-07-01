import os
import random
import librosa
import soundfile as sf
import numpy as np

# -----------------------------
# Step 0: Define original dataset paths
# -----------------------------
copd_dir = 'data/copd'
noncopd_dir = 'data/noncopd'

# -----------------------------
# Step 1: Define output directories
# -----------------------------
balanced_copd_dir = 'data_balanced/copd'
balanced_noncopd_dir = 'data_balanced/noncopd'

# Create folders if they don't exist
os.makedirs(balanced_copd_dir, exist_ok=True)
os.makedirs(balanced_noncopd_dir, exist_ok=True)

print("Folders created:", balanced_copd_dir, balanced_noncopd_dir)

# -----------------------------
# Step 2: Copy COPD files as is
# -----------------------------
for f in os.listdir(copd_dir):
    src = os.path.join(copd_dir, f)
    dst = os.path.join(balanced_copd_dir, f)
    if os.path.isfile(src):
        data, sr = librosa.load(src, sr=None)
        sf.write(dst, data, sr)

# -----------------------------
# Step 3: Define augmentation functions
# -----------------------------
def add_noise(data, noise_factor=0.005):
    noise = np.random.randn(len(data))
    return data + noise_factor * noise

def pitch_shift(data, sr, n_steps=2):
    return librosa.effects.pitch_shift(data, sr=sr, n_steps=n_steps)

def time_stretch(data, rate=1.1):
    return librosa.effects.time_stretch(y=data, rate=rate)

def volume_change(data, factor=1.2):
    return data * factor

# -----------------------------
# Step 4: Oversample & augment nonCOPD
# -----------------------------
copd_count = len([f for f in os.listdir(copd_dir) if os.path.isfile(os.path.join(copd_dir, f))])
noncopd_files = [f for f in os.listdir(noncopd_dir) if os.path.isfile(os.path.join(noncopd_dir, f))]

# First, copy all original nonCOPD files
for f in noncopd_files:
    data, sr = librosa.load(os.path.join(noncopd_dir, f), sr=None)
    sf.write(os.path.join(balanced_noncopd_dir, f), data, sr)

# Then augment to match COPD count
current_count = len(noncopd_files)
i = 0  # Counter for augmented files

while current_count < copd_count:
    f = random.choice(noncopd_files)
    file_path = os.path.join(noncopd_dir, f)
    
    # Load audio
    data, sr = librosa.load(file_path, sr=None)
    
    # Randomly choose augmentation
    aug_choice = random.choice(['noise', 'pitch', 'stretch', 'volume'])
    
    if aug_choice == 'noise':
        augmented_data = add_noise(data)
    elif aug_choice == 'pitch':
        n_steps = random.choice([-2, -1, 1, 2])
        augmented_data = pitch_shift(data, sr, n_steps)
    elif aug_choice == 'stretch':
        rate = random.uniform(0.8, 1.2)
        augmented_data = time_stretch(data, rate)
    elif aug_choice == 'volume':
        factor = random.uniform(0.7, 1.3)
        augmented_data = volume_change(data, factor)
    
    # Save augmented file
    new_file_name = f.split('.')[0] + f'_aug{i}_{aug_choice}.wav'
    sf.write(os.path.join(balanced_noncopd_dir, new_file_name), augmented_data, sr)
    
    current_count += 1
    i += 1
    
    if i % 10 == 0:
        print(f"Generated {i} augmented files...")

# -----------------------------
# Step 5: Print results
# -----------------------------
print("\n=== Balancing Complete ===")
print("Balanced COPD files:", len(os.listdir(balanced_copd_dir)))
print("Balanced nonCOPD files:", len(os.listdir(balanced_noncopd_dir)))