"""Candidate-related Pydantic schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class CandidateResponse(BaseModel):
    id: str
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    resume_filename: Optional[str] = None
    overall_score: Optional[float] = None
    rank: Optional[int] = None
    status: str
    adversarial_flags: dict = Field(default_factory=dict)
    created_at: Optional[datetime] = None


class ScoreDetail(BaseModel):
    technical_depth: float = 0.0
    project_complexity: float = 0.0
    stack_alignment: float = 0.0
    production_experience: float = 0.0
    learning_velocity: float = 0.0
    documentation_quality: float = 0.0
    domain_relevance: float = 0.0
    communication_clarity: float = 0.0
    composite_score: float = 0.0
    score_justifications: dict = Field(default_factory=dict)
    growth_trajectory: dict = Field(default_factory=dict)


class QuestionDetail(BaseModel):
    id: str
    question_type: str
    question_order: int
    question_text: str
    target_dimension: Optional[str] = None
    target_skill: Optional[str] = None
    evaluation_criteria: dict = Field(default_factory=dict)


class CandidateDetailResponse(BaseModel):
    id: str
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    resume_filename: Optional[str] = None
    overall_score: Optional[float] = None
    rank: Optional[int] = None
    status: str
    parsed_data: dict = Field(default_factory=dict)
    adversarial_flags: dict = Field(default_factory=dict)
    scores: Optional[ScoreDetail] = None
    interview_questions: list[QuestionDetail] = Field(default_factory=list)
    created_at: Optional[datetime] = None


class CandidateListResponse(BaseModel):
    job_id: str
    job_title: str
    candidates: list[CandidateResponse]
    total: int
