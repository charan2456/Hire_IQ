"""
Report API Routes
Bias audit reports and analytics.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import get_db
from src.services.report_service import ReportService
from src.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.get("/report/{job_id}/bias", summary="Get bias audit report")
async def get_bias_report(
    job_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate a bias audit report for a job.
    Shows score distributions by university, location, experience level, and degree.
    Includes fairness metrics and full decision audit trail.
    """
    service = ReportService(db)
    report = await service.generate_bias_report(job_id)

    if "error" in report:
        raise HTTPException(status_code=404, detail=report["error"])

    return report
