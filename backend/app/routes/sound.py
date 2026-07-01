"""
Sound analysis routes - Upload and analyze breathing sounds
"""
import os
import uuid
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from app.services.sound_analyzer import sound_analyzer
from app.models.assessment import AssessmentResponse, create_assessment_document
from app.middleware.auth import get_current_user
from app.database import get_database
from app.config import settings

router = APIRouter(prefix="/api/predict", tags=["Sound Analysis"])


@router.post("/sound", response_model=AssessmentResponse)
async def analyze_sound(
    audio: UploadFile = File(..., description="Breathing sound audio file (WAV, MP3, etc.)"),
    current_user: dict = Depends(get_current_user),
):
    """
    Upload and analyze a breathing sound recording.
    Returns classification (Normal/Abnormal) with confidence and features.
    """
    # Validate file type
    allowed_types = [
        "audio/wav", "audio/wave", "audio/x-wav",
        "audio/mpeg", "audio/mp3",
        "audio/ogg", "audio/flac",
        "audio/m4a", "audio/x-m4a",
        "application/octet-stream",  # Allow unknown types from mobile
    ]

    # Save uploaded file
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    file_ext = os.path.splitext(audio.filename)[1] if audio.filename else ".wav"
    file_name = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, file_name)

    try:
        content = await audio.read()
        if len(content) < 1000:
            raise HTTPException(status_code=400, detail="Audio file too small. Please record a longer sample.")

        with open(file_path, "wb") as f:
            f.write(content)

        # Analyze sound
        result = sound_analyzer.analyze(file_path)

        # Calculate risk score from sound analysis
        if result["is_abnormal"]:
            risk_score = 50.0 + result.get("abnormality_score", 0.0) * 0.5
            risk_level = "HIGH" if risk_score > 75 else "MODERATE"
        else:
            risk_score = max(10.0, 50.0 - result["confidence"] * 0.4)
            risk_level = "LOW"

        # Save to database
        db = get_database()
        assessment_doc = create_assessment_document(
            user_id=current_user["id"],
            assessment_type="sound",
            sound_result=result,
            overall_risk_score=round(risk_score, 2),
            overall_risk_level=risk_level,
        )

        insert_result = await db.assessments.insert_one(assessment_doc)
        assessment_id = str(insert_result.inserted_id)

        return AssessmentResponse(
            id=assessment_id,
            user_id=current_user["id"],
            assessment_type="sound",
            sound_result=result,
            overall_risk_score=round(risk_score, 2),
            overall_risk_level=risk_level,
            created_at=assessment_doc["created_at"],
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Sound analysis failed: {str(e)}")
    finally:
        # Clean up uploaded file
        if os.path.exists(file_path):
            os.remove(file_path)
