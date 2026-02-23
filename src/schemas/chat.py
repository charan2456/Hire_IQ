"""Chat-related Pydantic schemas."""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    query: str = Field(..., description="Natural language question")
    job_id: str = Field(..., description="Job ID to scope the search")
    top_k: int = Field(default=10, ge=1, le=50, description="Number of chunks to retrieve")


class CitationResponse(BaseModel):
    candidate_name: str
    candidate_id: str
    section: str
    page_number: int = 1
    relevant_text: str = ""
    relevance_score: float = 0.0


class ChatResponse(BaseModel):
    answer: str
    citations: list[dict] = Field(default_factory=list)
    query: str
