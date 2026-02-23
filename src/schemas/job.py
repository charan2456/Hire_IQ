"""Job-related Pydantic schemas."""

from typing import Optional

from pydantic import BaseModel


class JobResponse(BaseModel):
    id: str
    title: str
    company: Optional[str] = None
    status: str
