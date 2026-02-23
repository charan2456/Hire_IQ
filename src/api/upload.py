"""
Upload API Routes
Handles JD and resume file uploads.
"""

from fastapi import APIRouter, Depends, File, Form, UploadFile, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import get_db
from src.schemas.job import JobResponse
from src.schemas.candidate import CandidateResponse
from src.services.ingestion_service import IngestionService
from src.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.post("/upload", response_model=dict, summary="Upload JD and resumes")
async def upload_job_and_resumes(
    title: str = Form(..., description="Job title"),
    description: str = Form(..., description="Full job description text"),
    company: str = Form(None, description="Company name (optional)"),
    resumes: list[UploadFile] = File(..., description="Resume PDF/DOCX files"),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a job description along with candidate resumes.
    Creates the job record and stores all resume files.
    """
    # Validate file types
    allowed_extensions = {".pdf", ".docx", ".doc"}
    for resume in resumes:
        ext = "." + resume.filename.rsplit(".", 1)[-1].lower() if "." in resume.filename else ""
        if ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type: {resume.filename}. Allowed: {allowed_extensions}",
            )

    service = IngestionService(db)

    # Create job
    job = await service.create_job(title=title, description=description, company=company)

    # Upload resumes
    candidates = []
    for resume in resumes:
        candidate = await service.upload_resume(
            file=resume.file,
            filename=resume.filename,
            job_id=job.id,
        )
        candidates.append({
            "id": candidate.id,
            "name": candidate.name,
            "filename": candidate.resume_filename,
            "status": candidate.status,
        })

    logger.info("upload_complete", job_id=job.id, resumes_count=len(candidates))

    return {
        "job_id": job.id,
        "job_title": job.title,
        "candidates_uploaded": len(candidates),
        "candidates": candidates,
        "message": f"Successfully uploaded {len(candidates)} resumes. "
                   f"Run POST /api/v1/screen/{job.id} to start screening.",
    }
