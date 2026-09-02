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
from app.services.fusion_service import fusion_model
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
    # Audio source metadata
    audio_source: str = Form("recorded"),  # 'recorded' or 'uploaded'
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
    audio_filename = None  # Track uploaded filename
    if audio and audio.filename:
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        
        # Generate temporary WAV file path
        temp_wav_name = f"{uuid.uuid4()}.wav"
        audio_path = os.path.join(settings.UPLOAD_DIR, temp_wav_name)
        audio_filename = audio.filename  # Store original filename
        
        try:
            # Read and validate audio file
            content = await audio.read()
            if not content:
                raise HTTPException(status_code=400, detail="Audio file is empty.")
            
            # Import audio validator
            from app.services.audio_validator import (
                audio_validator,
                UnsupportedFormatError,
                FileTooLargeError,
                FileTooSmallError,
                AudioProcessingError,
            )
            
            try:
                # Validate and convert to standard WAV format
                wav_bytes, original_format, status = audio_validator.validate_and_convert(
                    content=content,
                    filename=audio.filename,
                    mimetype=audio.content_type,
                )
                
                # Write normalized WAV to temporary file
                with open(audio_path, "wb") as f:
                    f.write(wav_bytes)
                
                # Analyze sound using existing SoundAnalyzer pipeline
                sound_result = sound_analyzer.analyze(audio_path)
                
            except UnsupportedFormatError:
                raise HTTPException(
                    status_code=400,
                    detail="Unsupported audio format. Supported formats: WAV, MP3, M4A, OGG."
                )
            except FileTooLargeError:
                raise HTTPException(
                    status_code=413,
                    detail="Audio file exceeds the 25 MB maximum size."
                )
            except FileTooSmallError:
                raise HTTPException(
                    status_code=400,
                    detail="Audio file too small. Please record a longer sample."
                )
            except AudioProcessingError:
                raise HTTPException(
                    status_code=400,
                    detail="Unable to read this audio file. Please choose another file."
                )
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail="Audio analysis failed. Please try again."
            )
        finally:
            if audio_path and os.path.exists(audio_path):
                try:
                    os.remove(audio_path)
                except Exception:
                    pass  # Ignore cleanup errors

    # --- Fusion Model: unified prediction from symptoms + sound + comorbidities ---
    combined_risk, risk_level, recommendations, fusion_breakdown = (
        _calculate_combined_risk(symptoms_result, sound_result, symptoms_data)
    )

    combined_result = {
        "model_name": "COPD-DBN Fusion Model",
        "symptoms_result": symptoms_result,
        "sound_result": sound_result,
        "audio_source": audio_source,  # 'recorded' or 'uploaded'
        "fusion_breakdown": fusion_breakdown,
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
        audio_filename=audio_filename,  # Store uploaded filename if present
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
# Helper: Combined Risk Calculation (Late Fusion)
# ==============================

# Clinical Risk Factors — Comorbidities and Demographics
COMORBIDITY_KEYS = ["diabetes", "muscular", "hypertension", "atrial_fib", "ihd"]


def _calculate_comorbidity_risk(symptoms_input):
    """
    Calculate clinical risk from comorbidities and lifestyle factors.

    This is a clinical risk score, not a COPD probability. It reflects
    the presence of chronic conditions and smoking exposure that elevate
    COPD risk independent of the symptom-based DBN prediction.

    Returns:
        (comorbidity_risk_score_0_100, num_comorbidities)
    """
    if not symptoms_input:
        return 0.0, 0

    # Count chronic conditions (0-5)
    count = sum(1 for k in COMORBIDITY_KEYS if symptoms_input.get(k) == 1)

    # Each condition contributes ~20-22 points
    score = min(95.0, count * 22.0)

    # Smoking exposure (strongest COPD risk factor)
    if symptoms_input.get("smoking") == 2:  # Current smoker
        score = min(100.0, score + 20.0)
    elif symptoms_input.get("smoking") == 1:  # Former smoker
        score = min(100.0, score + 10.0)

    # Pack-history (cumulative smoking exposure)
    pack = float(symptoms_input.get("pack_history") or 0)
    score = min(100.0, score + min(15.0, pack * 0.5))

    return score, count


def _calculate_combined_risk(symptoms_result, sound_result, symptoms_input=None):
    """
    Late-Fusion Integration: Combine predictions from clinical DBN, audio model,
    and clinical risk factors using confidence-weighted averaging.

    This replaces the old hardcoded 50/30/20 fusion with a principled late-fusion
    approach that respects the models' own confidence outputs.

    Returns:
        (overall_risk, risk_level, recommendations, fusion_metadata)
    """
    recommendations = []

    # Extract clinical/symptom information
    comorbidity_risk, comorbidity_count = _calculate_comorbidity_risk(symptoms_input)

    # Collect recommendations from individual models
    if symptoms_result and "recommendations" in symptoms_result:
        recommendations.extend(symptoms_result.get("recommendations", []))

    if sound_result and sound_result.get("is_abnormal"):
        recommendations.append(
            "Abnormal breathing sounds detected. Consult a pulmonologist urgently."
        )
        recommendations.append(
            "Consider a spirometry test to assess lung function."
        )

    # --- Use Late-Fusion Service ---
    combined_risk, risk_level, fusion_metadata = fusion_model.calculate_integrated_risk(
        clinical_result=symptoms_result,
        audio_result=sound_result,
        comorbidity_risk=comorbidity_risk,
        symptoms_input=symptoms_input,
    )

    # Add comorbidity count to metadata for reference
    fusion_metadata["comorbidity_count"] = comorbidity_count

    # Deduplicate recommendations
    seen = set()
    unique_recs = []
    for r in recommendations:
        if r not in seen:
            seen.add(r)
            unique_recs.append(r)

    return combined_risk, risk_level, unique_recs, fusion_metadata
