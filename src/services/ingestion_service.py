"""
Ingestion Service
Handles file upload, storage, and database record creation.
"""

import uuid
from pathlib import Path
from typing import BinaryIO

from sqlalchemy.ext.asyncio import AsyncSession

from src.models.job import Job
from src.models.candidate import Candidate
from src.utils.file_handler import FileHandler
from src.utils.logging import get_logger

logger = get_logger(__name__)


class IngestionService:
    """Manages JD and resume uploads."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.file_handler = FileHandler()

    async def create_job(self, title: str, description: str, company: str | None = None) -> Job:
        """Create a new job entry."""
        job = Job(
            id=str(uuid.uuid4()),
            title=title,
            description=description,
            company=company,
            status="created",
        )
        self.db.add(job)
        await self.db.flush()

        logger.info("job_created", job_id=job.id, title=title)
        return job

    async def upload_resume(
        self,
        file: BinaryIO,
        filename: str,
        job_id: str,
    ) -> Candidate:
        """Upload and store a single resume, create candidate record."""
        # Save file to storage (S3 or local)
        storage_path = self.file_handler.save_file(file, filename, job_id)

        # Create candidate record
        candidate = Candidate(
            id=str(uuid.uuid4()),
            job_id=job_id,
            name=Path(filename).stem,  # Temporary name from filename
            resume_path=storage_path,
            resume_filename=filename,
            status="uploaded",
        )
        self.db.add(candidate)
        await self.db.flush()

        logger.info(
            "resume_uploaded",
            candidate_id=candidate.id,
            job_id=job_id,
            filename=filename,
        )
        return candidate

    async def upload_batch(
        self,
        files: list[tuple[BinaryIO, str]],
        job_id: str,
    ) -> list[Candidate]:
        """Upload multiple resumes in batch."""
        candidates = []
        for file, filename in files:
            candidate = await self.upload_resume(file, filename, job_id)
            candidates.append(candidate)
        return candidates
