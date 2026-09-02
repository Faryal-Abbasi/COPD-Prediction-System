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
│   │       ├── fusion_service.py   ← Confidence-weighted late-fusion integration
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

## � Multimodal Integration: Confidence-Weighted Late Fusion

The COPD assessment system combines predictions from two independent expert models:

### System Architecture
```
                    Patient Assessment
                          |
             ┌────────────┴────────────┐
             ↓                         ↓
      Clinical/Symptoms            Audio/Respiratory
             ↓                         ↓
       Existing DBN Model      Existing Audio Model
             ↓                         ↓
    Clinical Risk Score        Respiratory Risk Score
    + Confidence               + Confidence
             │                         │
             └────────────┬────────────┘
                          ↓
                    Late Fusion Layer
                          ↑
                          │
                  Clinical Risk Factors
                  (Comorbidities, Smoking)
                          ↓
              Integrated COPD Risk Score
                          ↓
           LOW / MODERATE / HIGH / VERY HIGH
```

### Why Late Fusion?

The available clinical dataset (1230 patients with severity labels) and audio dataset (1586 augmented samples with binary normal/COPD labels) do **NOT** contain shared patient identifiers. Therefore:

- ❌ Cannot train a joint end-to-end multimodal model on paired clinical/audio data
- ✅ Use late fusion: Combine independent model predictions at inference time

### Fusion Strategy: Confidence-Weighted Averaging

Each modality contributes to the final risk based on its **model confidence**, not arbitrary fixed weights:

1. **Clinical Branch**: Symptom DBN output with confidence score (0-100)
2. **Audio Branch**: Respiratory model output with confidence score (0-100)
3. **Clinical Risk Factors**: Comorbidities, smoking, pack-history with data completeness confidence

**Fusion Formula**:
```
Integrated Risk = Σ(Risk_i × Confidence_i) / Σ(Confidence_i)

Where:
  Risk_i = Individual branch risk score (0-100)
  Confidence_i = Branch model's reported confidence (0-1)
```

This approach is:
- **Principled**: Uses actual model confidence rather than arbitrary percentages
- **Explainable**: Weights determined by model outputs, not hardcoded
- **Adaptive**: Handles missing modalities gracefully
- **Robust**: Reduces impact of low-confidence predictions

### Example

Given inputs:
- Clinical DBN: Risk=75/100, Confidence=0.92
- Audio Model: Risk=60/100, Confidence=0.68
- Comorbidity Score: Risk=45/100, Data Completeness=0.85

Fusion calculates:
```
Integrated Risk = (75×0.92 + 60×0.68 + 45×0.85) / (0.92+0.68+0.85)
                = (69 + 40.8 + 38.25) / 2.45
                = 148.05 / 2.45
                ≈ 60.4 → "HIGH" Risk
```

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

### Audio Dataset
- **Original**: ~167 breathing recordings (40 COPD, 127 normal)
- **Processed**: 1586 augmented samples with MFCC features (10,000-dimensional)
- **Labels**: Binary (0=Normal, 1=COPD)
- **Note**: Audio and clinical datasets do NOT share patient identifiers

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
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Important**: Use `0.0.0.0` (not `127.0.0.1`) to allow Flutter app to connect from the mobile device on the network.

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

## � Flutter App Configuration & Authentication

### Important: All API endpoints require JWT authentication
The `/api/predict/*` endpoints require a valid JWT token. The Flutter app must:

1. **Register or Login** first:
   ```dart
   // POST /api/auth/register
   // or POST /api/auth/login
   // Response includes "access_token"
   ```

2. **Send Token in Requests**:
   ```dart
   final headers = {
     'Authorization': 'Bearer $token',
     'Content-Type': 'application/x-www-form-urlencoded', // For /api/predict/*
   };
   ```

3. **Assessment Submission** requires form data (not JSON):
   ```dart
   // POST /api/predict/combined
   // Send symptoms as form fields:
   // - age, pack_history, cat_score, had_score
   // - gender, smoking, diabetes, muscular
   // - hypertension, atrial_fib, ihd
   // Optionally attach audio file
   ```

4. **Network Configuration**:
   - Backend IP: `192.168.1.14` (your machine's local network IP)
   - Backend Port: `8000`
   - Full URL: `http://192.168.1.14:8000/api`
   - Flutter must be on the same WiFi network to access backend

### Troubleshooting Connection Issues
- ✅ Ensure backend is running: `python -m uvicorn app.main:app --host 0.0.0.0 --port 8000`
- ✅ Verify MongoDB is running: `mongod`
- ✅ Check Flutter device is on same network as PC
- ✅ Verify IP address: `ipconfig` (Windows) or `ifconfig` (Mac/Linux)
- ✅ Test connectivity: `Invoke-WebRequest -Uri 'http://192.168.1.14:8000/api/health'` (Windows PowerShell)

---

## �🔧 Technology Stack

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
