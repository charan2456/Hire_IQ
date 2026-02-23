"""Screening status schema."""

from pydantic import BaseModel


class ScreeningStatusResponse(BaseModel):
    job_id: str
    status: str
    total_candidates: int = 0
    parsed: int = 0
    scored: int = 0
    ranked: int = 0
    errors: int = 0
    current_step: str = "unknown"
    progress_pct: float = 0.0
