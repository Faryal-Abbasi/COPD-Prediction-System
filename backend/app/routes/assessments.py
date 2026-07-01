"""
Combined assessment routes - Symptoms + Sound combined, assessment history
"""
import os
import uuid
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from typing import Optional
from bson import ObjectId

from app.models.assessment import (
    SymptomsInput,
    AssessmentResponse,
    AssessmentListResponse,
    create_assessment_document,
)
from app.services.dbn_predictor import dbn_predictor
from app.services.sound_analyzer import sound_analyzer
from app.middleware.auth import get_current_user
from app.database import get_database
from app.config import settings

router = APIRouter(prefix="/api", tags=["Combined Assessment"])


@router.post("/predict/combined", response_model=AssessmentResponse)
async def combined_assessment(
    # Symptoms fields (sent as form data alongside audio file)
    age: int = Form(...),
    pack_history: float = Form(...),
    cat_score: float = Form(...),
    had_score: float = Form(...),
    gender: int = Form(...),
    smoking: int = Form(...),
    diabetes: int = Form(...),
    muscular: int = Form(...),
    hypertension: int = Form(...),
    atrial_fib: int = Form(...),
    ihd: int = Form(...),
    # Optional audio file
    audio: Optional[UploadFile] = File(None),
    current_user: dict = Depends(get_current_user),
):
    """
    Combined assessment: Symptoms DBN prediction + Sound analysis.
    Send symptoms as form fields and optionally attach an audio file.
    Returns a combined risk score and comprehensive recommendations.
    """
    symptoms_data = {
        "age": age,
        "pack_history": pack_history,
        "cat_score": cat_score,
        "had_score": had_score,
        "gender": gender,
        "smoking": smoking,
        "diabetes": diabetes,
        "muscular": muscular,
        "hypertension": hypertension,
        "atrial_fib": atrial_fib,
        "ihd": ihd,
    }

    # --- Symptoms Prediction ---
    symptoms_result = None
    if dbn_predictor.is_loaded:
        try:
            symptoms_result = dbn_predictor.predict(symptoms_data)
        except Exception as e:
            symptoms_result = {"error": str(e), "severity": "UNKNOWN", "risk_score": 50.0}

    # --- Sound Analysis ---
    sound_result = None
    audio_path = None
    if audio and audio.filename:
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        file_ext = os.path.splitext(audio.filename)[1] or ".wav"
        file_name = f"{uuid.uuid4()}{file_ext}"
        audio_path = os.path.join(settings.UPLOAD_DIR, file_name)

        try:
            content = await audio.read()
            with open(audio_path, "wb") as f:
                f.write(content)
            sound_result = sound_analyzer.analyze(audio_path)
        except Exception as e:
            sound_result = {
                "error": str(e),
                "classification": "Unknown",
                "confidence": 0.0,
                "is_abnormal": False,
            }
        finally:
            if audio_path and os.path.exists(audio_path):
                os.remove(audio_path)

    # --- Combined Risk Score ---
    combined_risk, risk_level, recommendations = _calculate_combined_risk(
        symptoms_result, sound_result
    )

    combined_result = {
        "symptoms_result": symptoms_result,
        "sound_result": sound_result,
        "overall_risk_score": combined_risk,
        "overall_risk_level": risk_level,
        "recommendations": recommendations,
    }

    # Save to database
    db = get_database()
    assessment_doc = create_assessment_document(
        user_id=current_user["id"],
        assessment_type="combined",
        symptoms_input=symptoms_data,
        symptoms_result=symptoms_result,
        sound_result=sound_result,
        combined_result=combined_result,
        overall_risk_score=combined_risk,
        overall_risk_level=risk_level,
    )

    insert_result = await db.assessments.insert_one(assessment_doc)
    assessment_id = str(insert_result.inserted_id)

    return AssessmentResponse(
        id=assessment_id,
        user_id=current_user["id"],
        assessment_type="combined",
        symptoms_input=symptoms_data,
        symptoms_result=symptoms_result,
        sound_result=sound_result,
        combined_result=combined_result,
        overall_risk_score=combined_risk,
        overall_risk_level=risk_level,
        created_at=assessment_doc["created_at"],
    )


@router.get("/assessments", response_model=AssessmentListResponse)
async def get_assessments(
    limit: int = 20,
    skip: int = 0,
    assessment_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
):
    """Get assessment history for the current user."""
    db = get_database()

    query = {"user_id": current_user["id"]}
    if assessment_type:
        query["assessment_type"] = assessment_type

    total = await db.assessments.count_documents(query)
    cursor = db.assessments.find(query).sort("created_at", -1).skip(skip).limit(limit)

    assessments = []
    async for doc in cursor:
        assessments.append(
            AssessmentResponse(
                id=str(doc["_id"]),
                user_id=doc["user_id"],
                assessment_type=doc["assessment_type"],
                symptoms_input=doc.get("symptoms_input"),
                symptoms_result=doc.get("symptoms_result"),
                sound_result=doc.get("sound_result"),
                combined_result=doc.get("combined_result"),
                overall_risk_score=doc.get("overall_risk_score", 0),
                overall_risk_level=doc.get("overall_risk_level", "UNKNOWN"),
                created_at=doc["created_at"],
            )
        )

    return AssessmentListResponse(assessments=assessments, total=total)


@router.get("/assessments/{assessment_id}", response_model=AssessmentResponse)
async def get_assessment(
    assessment_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Get a specific assessment by ID."""
    db = get_database()

    try:
        doc = await db.assessments.find_one({
            "_id": ObjectId(assessment_id),
            "user_id": current_user["id"],
        })
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid assessment ID")

    if not doc:
        raise HTTPException(status_code=404, detail="Assessment not found")

    return AssessmentResponse(
        id=str(doc["_id"]),
        user_id=doc["user_id"],
        assessment_type=doc["assessment_type"],
        symptoms_input=doc.get("symptoms_input"),
        symptoms_result=doc.get("symptoms_result"),
        sound_result=doc.get("sound_result"),
        combined_result=doc.get("combined_result"),
        overall_risk_score=doc.get("overall_risk_score", 0),
        overall_risk_level=doc.get("overall_risk_level", "UNKNOWN"),
        created_at=doc["created_at"],
    )


@router.delete("/assessments/{assessment_id}")
async def delete_assessment(
    assessment_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Delete an assessment."""
    db = get_database()

    try:
        result = await db.assessments.delete_one({
            "_id": ObjectId(assessment_id),
            "user_id": current_user["id"],
        })
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid assessment ID")

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Assessment not found")

    return {"message": "Assessment deleted successfully"}


# ==============================
# Helper: Combined Risk Calculation
# ==============================

def _calculate_combined_risk(symptoms_result, sound_result):
    """
    Calculate combined risk score from symptoms and sound analysis.

    Weights:
    - Symptoms: 70% (primary indicator)
    - Sound: 30% (supplementary indicator)
    """
    recommendations = []

    # Get symptoms risk
    symptoms_risk = 0.0
    if symptoms_result and "risk_score" in symptoms_result:
        symptoms_risk = symptoms_result["risk_score"]
        recommendations.extend(symptoms_result.get("recommendations", []))

    # Get sound risk
    sound_risk = 0.0
    if sound_result:
        if sound_result.get("is_abnormal"):
            sound_risk = 50.0 + sound_result.get("abnormality_score", 0.0) * 0.5
            recommendations.append(
                "Abnormal breathing sounds detected. Consult a pulmonologist urgently."
            )
            recommendations.append(
                "Consider a spirometry test to assess lung function."
            )
        else:
            sound_risk = max(10.0, 50.0 - sound_result.get("confidence", 50.0) * 0.4)

    # Weighted combination
    if symptoms_result and sound_result:
        combined_risk = symptoms_risk * 0.7 + sound_risk * 0.3
    elif symptoms_result:
        combined_risk = symptoms_risk
    elif sound_result:
        combined_risk = sound_risk
    else:
        combined_risk = 0.0

    combined_risk = round(min(max(combined_risk, 0.0), 100.0), 2)

    # Determine risk level
    if combined_risk < 30:
        risk_level = "LOW"
    elif combined_risk < 55:
        risk_level = "MODERATE"
    elif combined_risk < 80:
        risk_level = "HIGH"
    else:
        risk_level = "VERY HIGH"

    # Deduplicate recommendations
    seen = set()
    unique_recs = []
    for r in recommendations:
        if r not in seen:
            seen.add(r)
            unique_recs.append(r)

    return combined_risk, risk_level, unique_recs
