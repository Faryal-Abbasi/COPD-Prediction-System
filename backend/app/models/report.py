"""
Report model - PDF report metadata storage
"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ReportResponse(BaseModel):
    id: str
    user_id: str
    assessment_id: str
    file_path: str
    file_name: str
    created_at: datetime


def create_report_document(
    user_id: str,
    assessment_id: str,
    file_path: str,
    file_name: str,
) -> dict:
    return {
        "user_id": user_id,
        "assessment_id": assessment_id,
        "file_path": file_path,
        "file_name": file_name,
        "created_at": datetime.utcnow(),
    }
