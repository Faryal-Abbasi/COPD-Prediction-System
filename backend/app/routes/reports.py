"""
Reports routes - Generate and download PDF reports
"""
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse
from bson import ObjectId
from app.services.report_generator import report_generator
from app.models.report import ReportResponse, create_report_document
from app.middleware.auth import get_current_user
from app.database import get_database
import os

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.post("/generate/{assessment_id}", response_model=ReportResponse)
async def generate_report(
    assessment_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Generate a PDF report for a specific assessment.
    The assessment must belong to the current user.
    """
    db = get_database()

    # Find the assessment
    try:
        assessment = await db.assessments.find_one({
            "_id": ObjectId(assessment_id),
            "user_id": current_user["id"],
        })
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid assessment ID")

    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    # Generate PDF
    try:
        file_path, file_name = report_generator.generate_report(
            user=current_user,
            assessment={
                **assessment,
                "_id": str(assessment["_id"]),
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Report generation failed: {str(e)}")

    # Save report metadata to database
    report_doc = create_report_document(
        user_id=current_user["id"],
        assessment_id=assessment_id,
        file_path=file_path,
        file_name=file_name,
    )
    result = await db.reports.insert_one(report_doc)
    report_id = str(result.inserted_id)

    return ReportResponse(
        id=report_id,
        user_id=current_user["id"],
        assessment_id=assessment_id,
        file_path=file_path,
        file_name=file_name,
        created_at=report_doc["created_at"],
    )


@router.get("/download/{report_id}")
async def download_report(
    report_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Download a previously generated PDF report."""
    db = get_database()

    try:
        report = await db.reports.find_one({
            "_id": ObjectId(report_id),
            "user_id": current_user["id"],
        })
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid report ID")

    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    file_path = report["file_path"]
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Report file not found on server")

    return FileResponse(
        path=file_path,
        filename=report["file_name"],
        media_type="application/pdf",
    )


@router.get("/", response_model=list)
async def list_reports(
    current_user: dict = Depends(get_current_user),
):
    """List all reports for the current user."""
    db = get_database()
    cursor = db.reports.find({"user_id": current_user["id"]}).sort("created_at", -1)

    reports = []
    async for doc in cursor:
        reports.append(
            ReportResponse(
                id=str(doc["_id"]),
                user_id=doc["user_id"],
                assessment_id=doc["assessment_id"],
                file_path=doc["file_path"],
                file_name=doc["file_name"],
                created_at=doc["created_at"],
            ).model_dump()
        )

    return reports
