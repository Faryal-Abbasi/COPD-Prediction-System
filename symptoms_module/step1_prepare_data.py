import pandas as pd
import os

# ----------------------------
# Load Dataset
# ----------------------------

DATA_PATH = os.path.join("data", "Symptoms dataset.csv")

df = pd.read_csv(DATA_PATH)

print("\nOriginal Dataset Shape:", df.shape)


# ----------------------------
# Drop Unnecessary Columns
# ----------------------------


drop_cols = [
    'ID',
    'MWT1', 'MWT2', 'MWT1Best',
    'FEV1', 'FEV1PRED',
    'FVC', 'FVCPRED',
    'SGRQ'
]

df = df.drop(columns=drop_cols)

print("After Dropping Unnecessary Columns:", df.shape)


# ----------------------------
# Select Features for Symptoms Module
# ----------------------------

features = [
    'AGE',
    'PackHistory',
    'CAT',
    'HAD',
    'gender',
    'smoking',
    'Diabetes',
    'muscular',
    'hypertension',
    'AtrialFib',
    'IHD'
]

X = df[features]
y = df['COPDSEVERITY']


# ----------------------------
# Basic Checks
# ----------------------------

print("\nFeature Matrix Shape:", X.shape)

print("\nClass Distribution:")
print(y.value_counts())

print("\nMissing Values:")
print(X.isnull().sum())
