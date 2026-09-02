"""
Assessment model - stores symptoms predictions, sound analysis results, and combined assessments
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime


# ---------- Symptoms Request ----------

class SymptomsInput(BaseModel):
    """Input symptoms for COPD risk prediction"""
    age: int = Field(..., ge=18, le=120, description="Patient age")
    pack_history: float = Field(..., ge=0, description="Pack-years of smoking history")
    cat_score: float = Field(..., ge=0, le=40, description="COPD Assessment Test score (0-40)")
    had_score: float = Field(..., ge=0, le=42, description="Hospital Anxiety and Depression score (0-42)")
    gender: int = Field(..., ge=0, le=1, description="0=Female, 1=Male")
    smoking: int = Field(..., ge=0, le=2, description="0=Never, 1=Former, 2=Current")
    diabetes: int = Field(..., ge=0, le=1, description="0=No, 1=Yes")
    muscular: int = Field(..., ge=0, le=1, description="0=No, 1=Yes")
    hypertension: int = Field(..., ge=0, le=1, description="0=No, 1=Yes")
    atrial_fib: int = Field(..., ge=0, le=1, description="0=No, 1=Yes")
    ihd: int = Field(..., ge=0, le=1, description="0=No, 1=Yes (Ischemic Heart Disease)")


# ---------- Prediction Results ----------

class SymptomsPrediction(BaseModel):
    severity: str  # MILD, MODERATE, SEVERE, VERY SEVERE
    risk_score: float  # 0-100 percentage
    confidence: float  # model confidence
    class_probabilities: Dict[str, float]
    recommendations: List[str]


class SoundPrediction(BaseModel):
    classification: str  # "Normal" or "Abnormal"
    confidence: float
    features_analyzed: Dict[str, float]
    is_abnormal: bool


class CombinedAssessment(BaseModel):
    symptoms_result: Optional[SymptomsPrediction] = None
    sound_result: Optional[SoundPrediction] = None
    overall_risk_score: float  # Weighted combined score 0-100
    overall_risk_level: str  # LOW, MODERATE, HIGH, VERY HIGH
    recommendations: List[str]


# ---------- Response ----------

class AssessmentResponse(BaseModel):
    id: str
    user_id: str
    assessment_type: str  # "symptoms", "sound", "combined"
    symptoms_input: Optional[Dict] = None
    symptoms_result: Optional[Dict] = None
    sound_result: Optional[Dict] = None
    combined_result: Optional[Dict] = None
    overall_risk_score: float
    overall_risk_level: str
    created_at: datetime


class AssessmentListResponse(BaseModel):
    assessments: List[AssessmentResponse]
    total: int


# ---------- Database Document ----------

def create_assessment_document(
    user_id: str,
    assessment_type: str,
    symptoms_input: dict = None,
    symptoms_result: dict = None,
    sound_result: dict = None,
    combined_result: dict = None,
    overall_risk_score: float = 0.0,
    overall_risk_level: str = "UNKNOWN",
    audio_filename: str = None,
) -> dict:
    return {
        "user_id": user_id,
        "assessment_type": assessment_type,
        "symptoms_input": symptoms_input,
        "symptoms_result": symptoms_result,
        "sound_result": sound_result,
        "combined_result": combined_result,
        "overall_risk_score": overall_risk_score,
        "overall_risk_level": overall_risk_level,
        "audio_filename": audio_filename,  # Track uploaded filename for uploaded audio
        "created_at": datetime.utcnow(),
    }
