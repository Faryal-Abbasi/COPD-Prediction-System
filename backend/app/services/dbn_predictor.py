"""
DBN Predictor Service - Loads trained DBN model and makes COPD severity predictions
"""
import os
import torch
import torch.nn as nn
import numpy as np
import joblib
from typing import Dict, List, Tuple

from app.config import settings


# ==============================
# DBN Architecture (must match training)
# ==============================

class DBN(nn.Module):
    """Deep Belief Network for COPD severity classification."""

    def __init__(self, input_size=11, hidden1=64, hidden2=32, num_classes=4):
        super().__init__()
        self.fc1 = nn.Linear(input_size, hidden1)
        self.bn1 = nn.BatchNorm1d(hidden1)
        self.drop1 = nn.Dropout(0.3)

        self.fc2 = nn.Linear(hidden1, hidden2)
        self.bn2 = nn.BatchNorm1d(hidden2)
        self.drop2 = nn.Dropout(0.3)

        self.out = nn.Linear(hidden2, num_classes)

    def forward(self, x):
        x = self.drop1(torch.relu(self.bn1(self.fc1(x))))
        x = self.drop2(torch.relu(self.bn2(self.fc2(x))))
        return self.out(x)


# ==============================
# Severity Risk Mapping
# ==============================

SEVERITY_RISK_SCORES = {
    "MILD": 25.0,
    "MODERATE": 50.0,
    "SEVERE": 75.0,
    "VERY SEVERE": 95.0,
}

SEVERITY_RECOMMENDATIONS = {
    "MILD": [
        "Maintain a healthy lifestyle with regular exercise.",
        "Avoid exposure to smoke, dust, and air pollutants.",
        "Get annual flu vaccination and pneumonia vaccine.",
        "Monitor symptoms and schedule regular check-ups.",
        "Consider pulmonary rehabilitation if breathlessness worsens.",
    ],
    "MODERATE": [
        "Consult a pulmonologist for a detailed evaluation.",
        "Use prescribed bronchodilators regularly.",
        "Enroll in a pulmonary rehabilitation program.",
        "Quit smoking immediately if currently a smoker.",
        "Monitor oxygen levels regularly with a pulse oximeter.",
        "Get flu and pneumococcal vaccinations annually.",
    ],
    "SEVERE": [
        "Seek urgent consultation with a pulmonologist.",
        "Use combination inhalers (LABA + ICS) as prescribed.",
        "Consider long-term oxygen therapy if oxygen levels are low.",
        "Participate in supervised pulmonary rehabilitation.",
        "Create an action plan for managing flare-ups (exacerbations).",
        "Avoid cold air and respiratory infections.",
        "Discuss surgical options with your doctor if applicable.",
    ],
    "VERY SEVERE": [
        "URGENT: Schedule an immediate appointment with a pulmonologist.",
        "Long-term oxygen therapy is likely necessary.",
        "Discuss lung volume reduction surgery or transplant options.",
        "Have an emergency action plan ready for acute exacerbations.",
        "Ensure continuous monitoring of oxygen saturation.",
        "Consider palliative care consultation for symptom management.",
        "Keep emergency medications readily available at all times.",
    ],
}


# ==============================
# Predictor Class
# ==============================

class DBNPredictor:
    """Service class to load model and make predictions."""

    def __init__(self):
        self.model = None
        self.scaler = None
        self.label_encoder = None
        self.is_loaded = False
        self.feature_names = [
            "AGE", "PackHistory", "CAT", "HAD",
            "gender", "smoking", "Diabetes", "muscular",
            "hypertension", "AtrialFib", "IHD"
        ]

    def load_model(self):
        """Load the trained DBN model, scaler, and label encoder."""
        try:
            # Resolve paths relative to backend/
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))

            model_path = os.path.join(base_dir, settings.SYMPTOMS_MODEL_PATH)
            scaler_path = os.path.join(base_dir, settings.SYMPTOMS_SCALER_PATH)
            encoder_path = os.path.join(base_dir, settings.SYMPTOMS_ENCODER_PATH)

            # Load scaler
            self.scaler = joblib.load(scaler_path)

            # Load label encoder
            self.label_encoder = joblib.load(encoder_path)

            # Load DBN model
            self.model = DBN(
                input_size=11,
                hidden1=64,
                hidden2=32,
                num_classes=len(self.label_encoder.classes_),
            )
            self.model.load_state_dict(torch.load(model_path, map_location="cpu"))
            self.model.eval()

            self.is_loaded = True
            print(f"DBN Model loaded successfully. Classes: {list(self.label_encoder.classes_)}")

        except Exception as e:
            print(f"Error loading DBN model: {e}")
            self.is_loaded = False
            raise

    def predict(self, symptoms: Dict) -> Dict:
        """
        Predict COPD severity from symptoms.

        Args:
            symptoms: dict with keys matching SymptomsInput fields

        Returns:
            dict with severity, risk_score, confidence, class_probabilities, recommendations
        """
        if not self.is_loaded:
            raise RuntimeError("Model not loaded. Call load_model() first.")

        # Build feature vector in the correct order
        feature_vector = np.array([[
            symptoms["age"],
            symptoms["pack_history"],
            symptoms["cat_score"],
            symptoms["had_score"],
            symptoms["gender"],
            symptoms["smoking"],
            symptoms["diabetes"],
            symptoms["muscular"],
            symptoms["hypertension"],
            symptoms["atrial_fib"],
            symptoms["ihd"],
        ]], dtype=np.float32)

        # Scale features
        feature_scaled = self.scaler.transform(feature_vector)

        # Run inference
        with torch.no_grad():
            input_tensor = torch.FloatTensor(feature_scaled)
            logits = self.model(input_tensor)
            probabilities = torch.softmax(logits, dim=1).numpy()[0]
            predicted_class = int(np.argmax(probabilities))

        # Decode prediction
        severity = self.label_encoder.inverse_transform([predicted_class])[0]
        confidence = float(probabilities[predicted_class])

        # Build class probability map
        class_probs = {}
        for i, class_name in enumerate(self.label_encoder.classes_):
            class_probs[class_name] = round(float(probabilities[i]) * 100, 2)

        # Calculate risk score (weighted by probabilities)
        risk_score = 0.0
        for class_name, prob in zip(self.label_encoder.classes_, probabilities):
            risk_score += SEVERITY_RISK_SCORES.get(class_name, 50.0) * prob
        risk_score = round(float(risk_score), 2)

        # Get recommendations
        recommendations = SEVERITY_RECOMMENDATIONS.get(severity, [])

        return {
            "severity": severity,
            "risk_score": risk_score,
            "confidence": round(confidence * 100, 2),
            "class_probabilities": class_probs,
            "recommendations": recommendations,
        }


# Singleton instance
dbn_predictor = DBNPredictor()
