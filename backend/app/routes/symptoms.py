"""
Symptoms prediction routes
"""
from fastapi import APIRouter, HTTPException, Depends
from app.models.assessment import (
    SymptomsInput,
    SymptomsPrediction,
    AssessmentResponse,
    create_assessment_document,
)
from app.services.dbn_predictor import dbn_predictor
from app.middleware.auth import get_current_user
from app.database import get_database
from bson import ObjectId

router = APIRouter(prefix="/api/predict", tags=["Symptoms Prediction"])


@router.post("/symptoms", response_model=AssessmentResponse)
async def predict_symptoms(
    symptoms: SymptomsInput,
    current_user: dict = Depends(get_current_user),
):
    """
    Predict COPD severity from patient symptoms using the DBN model.
    Saves assessment to database and returns prediction results.
    """
    if not dbn_predictor.is_loaded:
        raise HTTPException(status_code=503, detail="Symptoms model not loaded")

    try:
        # Run prediction
        result = dbn_predictor.predict(symptoms.model_dump())

        # Determine risk level from risk score
        risk_score = result["risk_score"]
        if risk_score < 30:
            risk_level = "LOW"
        elif risk_score < 55:
            risk_level = "MODERATE"
        elif risk_score < 80:
            risk_level = "HIGH"
        else:
            risk_level = "VERY HIGH"

        # Save to database
        db = get_database()
        assessment_doc = create_assessment_document(
            user_id=current_user["id"],
            assessment_type="symptoms",
            symptoms_input=symptoms.model_dump(),
            symptoms_result=result,
            overall_risk_score=risk_score,
            overall_risk_level=risk_level,
        )

        insert_result = await db.assessments.insert_one(assessment_doc)
        assessment_id = str(insert_result.inserted_id)

        return AssessmentResponse(
            id=assessment_id,
            user_id=current_user["id"],
            assessment_type="symptoms",
            symptoms_input=symptoms.model_dump(),
            symptoms_result=result,
            overall_risk_score=risk_score,
            overall_risk_level=risk_level,
            created_at=assessment_doc["created_at"],
        )

    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")
