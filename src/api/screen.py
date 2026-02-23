"""
Screening API Routes
Triggers and monitors the screening pipeline.
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import get_db, Job, Candidate
from src.models.base import async_session_factory
from src.schemas.score import ScreeningStatusResponse
from src.services.screening_service import ScreeningService
from src.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()

# In-memory status tracking (use Redis in production cluster)
_screening_status: dict[str, dict] = {}


@router.post("/screen/{job_id}", summary="Start screening pipeline")
async def start_screening(
    job_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Trigger the full screening pipeline for a job."""
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    result = await db.execute(
        select(Candidate).where(Candidate.job_id == job_id)
    )
    candidates = result.scalars().all()
    if not candidates:
        raise HTTPException(status_code=400, detail="No resumes uploaded for this job")

    _screening_status[job_id] = {
        "status": "running",
        "current_step": "parse_jd",
        "total_candidates": len(candidates),
        "parsed": 0,
        "scored": 0,
        "ranked": 0,
        "errors": 0,
    }

    job.status = "screening"

    # Pass jd_text to background task — it creates its own DB session
    jd_text = job.description
    background_tasks.add_task(_run_pipeline_background, job_id, jd_text)

    return {
        "job_id": job_id,
        "message": "Screening pipeline started",
        "total_candidates": len(candidates),
        "status_url": f"/api/v1/screen/{job_id}/status",
    }


async def _run_pipeline_background(job_id: str, jd_text: str):
    """
    Run screening pipeline in background with its own DB session.
    Background tasks must NOT reuse request-scoped sessions — those
    close when the HTTP response is sent.
    """
    async with async_session_factory() as db:
        try:
            service = ScreeningService(db)
            result = await service.run_screening(job_id=job_id, job_description=jd_text)

            _screening_status[job_id] = {
                "status": result.get("status", "completed"),
                "current_step": "completed",
                "total_candidates": result.get("total_candidates", 0),
                "parsed": result.get("total_candidates", 0),
                "scored": result.get("total_candidates", 0),
                "ranked": result.get("ranked", 0),
                "errors": len(result.get("errors", [])),
            }

            job_result = await db.execute(select(Job).where(Job.id == job_id))
            job = job_result.scalar_one_or_none()
            if job:
                job.status = "completed"
                await db.commit()

        except Exception as e:
            logger.error("background_screening_failed", job_id=job_id, error=str(e))
            _screening_status[job_id] = {
                "status": "failed",
                "current_step": "error",
                "total_candidates": 0,
                "parsed": 0,
                "scored": 0,
                "ranked": 0,
                "errors": 1,
            }
            await db.rollback()


@router.get("/screen/{job_id}/status", response_model=ScreeningStatusResponse, summary="Get screening status")
async def get_screening_status(job_id: str):
    """Get the current status of a screening pipeline."""
    status = _screening_status.get(job_id)
    if not status:
        raise HTTPException(status_code=404, detail=f"No screening in progress for job {job_id}")

    total = status.get("total_candidates", 1)
    completed_steps = sum([
        status.get("parsed", 0) > 0,
        status.get("scored", 0) > 0,
        status.get("ranked", 0) > 0,
    ])

    return ScreeningStatusResponse(
        job_id=job_id,
        status=status.get("status", "unknown"),
        total_candidates=total,
        parsed=status.get("parsed", 0),
        scored=status.get("scored", 0),
        ranked=status.get("ranked", 0),
        errors=status.get("errors", 0),
        current_step=status.get("current_step", "unknown"),
        progress_pct=min(100.0, (completed_steps / 3.0) * 100),
    )
