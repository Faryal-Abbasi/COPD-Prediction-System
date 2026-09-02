"""
Sound analysis routes - Upload and analyze breathing sounds
Supports WAV, MP3, M4A, OGG formats with automatic conversion to WAV.
"""
import os
import uuid
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from app.services.sound_analyzer import sound_analyzer
from app.services.audio_validator import (
    audio_validator,
    UnsupportedFormatError,
    FileTooLargeError,
    FileTooSmallError,
    AudioProcessingError,
)
from app.models.assessment import AssessmentResponse, create_assessment_document
from app.middleware.auth import get_current_user
from app.database import get_database
from app.config import settings

router = APIRouter(prefix="/api/predict", tags=["Sound Analysis"])


@router.post("/sound", response_model=AssessmentResponse)
async def analyze_sound(
    audio: UploadFile = File(..., description="Breathing sound audio file (WAV, MP3, M4A, OGG)"),
    current_user: dict = Depends(get_current_user),
):
    """
    Upload and analyze a breathing sound recording.
    Supports WAV, MP3, M4A, and OGG formats.
    Returns classification (Normal/Abnormal) with confidence and features.
    
    Maximum file size: 25 MB
    Recommended duration: 5-30 seconds (not enforced)
    """
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    
    # Generate temporary WAV file path
    temp_wav_name = f"{uuid.uuid4()}.wav"
    temp_wav_path = os.path.join(settings.UPLOAD_DIR, temp_wav_name)
    
    try:
        # Read uploaded file bytes
        content = await audio.read()
        if not content:
            raise HTTPException(status_code=400, detail="Audio file is empty.")
        
        # Extract original filename for tracking (sanitized)
        original_filename = audio.filename if audio.filename else "audio.wav"
        
        # Validate format, size, and convert to standard WAV format
        try:
            wav_bytes, original_format, status = audio_validator.validate_and_convert(
                content=content,
                filename=audio.filename,
                mimetype=audio.content_type,
            )
        except UnsupportedFormatError as e:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported audio format. Supported formats: WAV, MP3, M4A, OGG."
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
        except AudioProcessingError as e:
            raise HTTPException(
                status_code=400,
                detail="Unable to read this audio file. Please choose another file."
            )
        
        # Write normalized WAV to temporary file
        with open(temp_wav_path, "wb") as f:
            f.write(wav_bytes)
        
        # Analyze sound using existing SoundAnalyzer pipeline
        result = sound_analyzer.analyze(temp_wav_path)
        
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
            audio_filename=original_filename,  # Store uploaded filename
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
        raise HTTPException(
            status_code=500,
            detail="Audio analysis failed. Please try again."
        )
    finally:
        # Clean up temporary WAV file
        if os.path.exists(temp_wav_path):
            try:
                os.remove(temp_wav_path)
            except Exception:
                pass  # Ignore cleanup errors
