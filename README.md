# COPD Risk Assessment System using Deep Belief Networks (DBN)
## Final Year Project (FYP)

---

## 📋 Project Overview

A **COPD (Chronic Obstructive Pulmonary Disease) Risk Assessment System** that uses a **Deep Belief Network (DBN)** to predict COPD severity based on patient symptoms. The system includes:

1. **Symptoms-Based DBN Model** — Predicts COPD severity (MILD / MODERATE / SEVERE / VERY SEVERE)
2. **Breathing Sound Analysis** — Analyzes respiratory audio for abnormalities
3. **Nearby Doctor Finder** — Google Maps integration to find pulmonologists
4. **PDF Report Generator** — Creates detailed medical assessment reports
5. **RESTful Backend API** — FastAPI backend with MongoDB, JWT authentication
6. **Mobile App** (Future) — Flutter-based mobile application

---

## 🏗 Project Structure

```
COPD-DBN Symptoms/
├── backend/                    ← FastAPI Backend Server
│   ├── app/
│   │   ├── main.py             ← Application entry point
│   │   ├── config.py           ← Configuration (env variables)
│   │   ├── database.py         ← MongoDB connection (Motor async)
│   │   ├── middleware/
│   │   │   └── auth.py         ← JWT auth + bcrypt password hashing
│   │   ├── models/
│   │   │   ├── user.py         ← User schemas (register, login, profile)
│   │   │   ├── assessment.py   ← Assessment schemas (symptoms, sound, combined)
│   │   │   └── report.py       ← Report metadata schema
│   │   ├── routes/
│   │   │   ├── auth.py         ← POST /register, /login, GET/PUT /profile
│   │   │   ├── symptoms.py     ← POST /api/predict/symptoms
│   │   │   ├── sound.py        ← POST /api/predict/sound
│   │   │   ├── assessments.py  ← POST /api/predict/combined, GET /api/assessments
│   │   │   ├── doctors.py      ← GET /api/doctors/nearby, /details
│   │   │   └── reports.py      ← POST /generate, GET /download
│   │   └── services/
│   │       ├── dbn_predictor.py    ← DBN model loading & inference
│   │       ├── sound_analyzer.py   ← Audio feature extraction & classification
│   │       ├── maps_service.py     ← Google Places API integration
│   │       └── report_generator.py ← PDF generation with fpdf2
│   ├── .env                    ← Environment configuration
│   └── requirements.txt        ← Python dependencies
│
├── symptoms_module/            ← Training Pipeline (Steps 1-4)
│   ├── step1_prepare_data.py   ← Load & explore original CSV dataset
│   ├── step2_preprocessing.py  ← Scale features, encode labels
│   ├── step3_split_data.py     ← Train/Val/Test split
│   ├── step4_train_dbn.py      ← Original DBN training on 100 patients
│   ├── generate_dataset_v2.py  ← Synthetic 1230-patient dataset generator
│   └── train_dbn_v2.py         ← Full retraining with SMOTE + 5-fold CV
│
├── data/
│   ├── Symptoms dataset.csv    ← Original 100-patient clinical dataset
│   ├── COPD_dataset_1300.csv   ← Generated 1230-patient training dataset
│   ├── X_scaled.npy, y_encoded.npy ← Preprocessed arrays
│   └── splits/                 ← Train/Val/Test numpy arrays
│
├── models/
│   ├── dbn_best_model.pt       ← Trained DBN model weights (PyTorch)
│   └── symptoms_scaler.save    ← StandardScaler for feature normalization
│
├── saved_models/
│   ├── symptoms_label_encoder.pkl  ← LabelEncoder (MILD/MODERATE/SEVERE/VERY SEVERE)
│   └── symptoms_scaler.pkl         ← Additional scaler backup
│
├── test_api.py                 ← API test script (demo)
└── main.py                     ← Original pipeline runner
```

---

## 🧠 DBN Model Details

### Architecture
```
Input Layer  (11 features)
    ↓
Linear(11 → 64) → BatchNorm → ReLU → Dropout(0.3)    ← Hidden Layer 1
    ↓
Linear(64 → 32) → BatchNorm → ReLU → Dropout(0.3)    ← Hidden Layer 2
    ↓
Linear(32 → 4)  → Softmax                              ← Output (4 classes)
```

### 11 Input Features
| # | Feature | Type | Description |
|---|---------|------|-------------|
| 1 | AGE | Continuous | Patient age (40-85) |
| 2 | PackHistory | Continuous | Cigarette pack-years (0-100) |
| 3 | CAT | Continuous | COPD Assessment Test score (0-40) |
| 4 | HAD | Continuous | Hospital Anxiety & Depression score (0-21) |
| 5 | gender | Binary | 0=Female, 1=Male |
| 6 | smoking | Categorical | 0=Never, 1=Former, 2=Current |
| 7 | Diabetes | Binary | 0/1 |
| 8 | muscular | Binary | Muscular disease 0/1 |
| 9 | hypertension | Binary | 0/1 |
| 10 | AtrialFib | Binary | Atrial Fibrillation 0/1 |
| 11 | IHD | Binary | Ischemic Heart Disease 0/1 |

### 4 Output Classes (GOLD Guidelines)
- **MILD** — Low symptoms, early stage COPD
- **MODERATE** — Medium symptoms, needs regular medication
- **SEVERE** — High symptoms, significant lung function loss
- **VERY SEVERE** — Critical, may need oxygen therapy

### Training Results
- **Cross-Validation Accuracy**: 84.6% ± 4.3% (5-fold stratified CV)
- **Test Accuracy**: 78.4%
- **Per-Class Performance**:
  - MILD: 92% recall
  - MODERATE: 68% recall
  - SEVERE: 67% recall
  - VERY SEVERE: 90% recall

### Training Techniques Used
- **RBM Pre-training**: Restricted Boltzmann Machine unsupervised pre-training
- **SMOTE**: Synthetic Minority Oversampling for class balance
- **5-Fold Stratified Cross-Validation**: Robust accuracy estimation
- **Class-Weighted Loss**: Higher penalty for misclassifying rare classes
- **Early Stopping**: Prevents overfitting
- **Learning Rate Scheduling**: ReduceLROnPlateau

---

## 📊 Dataset Details

### Original Dataset
- **Source**: Clinical COPD patient data (100 patients)
- **Features**: 11 clinical features + severity label
- **Limitation**: Only 100 patients — insufficient for deep learning

### Synthetic Dataset (V2 — 1230 patients)
- **Generated using**: `symptoms_module/generate_dataset_v2.py`
- **Based on**: GOLD (Global Initiative for Chronic Obstructive Lung Disease) clinical guidelines
- **Method**: Statistical distributions derived from the original 100-patient dataset + medical literature
- **Class Distribution**:
  - MILD: 320 patients
  - MODERATE: 350 patients
  - SEVERE: 300 patients
  - VERY SEVERE: 260 patients
- **Key Separation**: CAT score means: 8 → 17 → 26 → 33 across severity levels
- **Correlations**: Features are inter-correlated realistically (e.g., more comorbidities with higher severity, smoking correlates with pack-history and age)

---

## 🚀 How to Run

### Prerequisites
- **Python 3.10+** (tested with 3.13)
- **MongoDB** running on `localhost:27017`
- **pip** for package installation

### Step 1: Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### Step 2: Start MongoDB
Make sure MongoDB is running:
```bash
mongod
```
Or if using MongoDB as a Windows service, it should already be running.

### Step 3: Start the Backend Server
```bash
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

You should see:
```
COPD Assessment System - Starting up...
Connected to MongoDB: copd_assessment
DBN Model loaded successfully. Classes: ['MILD', 'MODERATE', 'SEVERE', 'VERY SEVERE']
Server running at http://0.0.0.0:8000
API docs at http://0.0.0.0:8000/docs
```

### Step 4: Open API Documentation
Open in browser: **http://localhost:8000/docs**
This shows all API endpoints with interactive testing (Swagger UI).

### Step 5: Test APIs
```bash
python test_api.py
```
This will:
1. Check server health
2. Register a test user
3. Login and get JWT token
4. Predict COPD severity for a SEVERE patient
5. Predict COPD severity for a MILD patient
6. Show assessment history

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | System health check |
| POST | `/api/auth/register` | Register new user |
| POST | `/api/auth/login` | Login (returns JWT token) |
| GET | `/api/auth/profile` | Get user profile |
| PUT | `/api/auth/profile` | Update profile |
| POST | `/api/predict/symptoms` | **Predict COPD severity** (DBN model) |
| POST | `/api/predict/sound` | Analyze breathing sound |
| POST | `/api/predict/combined` | Combined assessment |
| GET | `/api/assessments` | Assessment history |
| DELETE | `/api/assessments/{id}` | Delete assessment |
| GET | `/api/doctors/nearby` | Find nearby pulmonologists |
| POST | `/api/reports/generate/{id}` | Generate PDF report |
| GET | `/api/reports/download/{id}` | Download PDF report |

---

## 🔧 Technology Stack

| Component | Technology |
|-----------|-----------|
| ML Model | PyTorch (Deep Belief Network) |
| Backend | FastAPI + Uvicorn |
| Database | MongoDB (Motor async driver) |
| Auth | JWT (python-jose) + bcrypt |
| Audio | librosa (MFCC, spectral features) |
| PDF | fpdf2 |
| Maps | Google Places API |
| Data Processing | NumPy, Pandas, scikit-learn, imbalanced-learn |

---

## 📱 Future Work
- Flutter mobile application with full API integration
- Real-time breathing sound recording
- Push notifications for medication reminders
- Integration with wearable devices (SpO2 sensors)

---

## 📝 How to Retrain the Model

If you want to regenerate the dataset and retrain:

```bash
# Step 1: Generate synthetic dataset
python -m symptoms_module.generate_dataset_v2

# Step 2: Train DBN model
python -m symptoms_module.train_dbn_v2
```

This will:
- Generate 1230 patient records in `data/COPD_dataset_1300.csv`
- Train with 5-fold cross-validation
- Save best model to `models/dbn_best_model.pt`
- Save scaler to `models/symptoms_scaler.save`
- Save label encoder to `saved_models/symptoms_label_encoder.pkl`
