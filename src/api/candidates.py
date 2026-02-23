"""
Candidates API Routes
CRUD operations for candidate data.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import get_db, Candidate, CandidateScore, Job, InterviewQuestion
from src.schemas.candidate import (
    CandidateResponse,
    CandidateDetailResponse,
    CandidateListResponse,
    ScoreDetail,
    QuestionDetail,
)
from src.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.get("/candidates/{job_id}", response_model=CandidateListResponse, summary="List candidates for a job")
async def list_candidates(
    job_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get ranked list of candidates for a job."""
    # Verify job
    job_result = await db.execute(select(Job).where(Job.id == job_id))
    job = job_result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    # Fetch candidates ordered by rank
    result = await db.execute(
        select(Candidate)
        .where(Candidate.job_id == job_id)
        .order_by(Candidate.rank.nullslast(), Candidate.created_at)
    )
    candidates = result.scalars().all()

    return CandidateListResponse(
        job_id=job_id,
        job_title=job.title,
        candidates=[
            CandidateResponse(
                id=c.id,
                name=c.name,
                email=c.email,
                phone=c.phone,
                location=c.location,
                resume_filename=c.resume_filename,
                overall_score=c.overall_score,
                rank=c.rank,
                status=c.status,
                adversarial_flags=c.adversarial_flags or {},
                created_at=c.created_at,
            )
            for c in candidates
        ],
        total=len(candidates),
    )


@router.get("/candidate/{candidate_id}", response_model=CandidateDetailResponse, summary="Get candidate details")
async def get_candidate_detail(
    candidate_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get full candidate details including scores, justifications, and questions."""
    result = await db.execute(
        select(Candidate).where(Candidate.id == candidate_id)
    )
    candidate = result.scalar_one_or_none()
    if not candidate:
        raise HTTPException(status_code=404, detail=f"Candidate {candidate_id} not found")

    # Fetch scores
    score_result = await db.execute(
        select(CandidateScore).where(CandidateScore.candidate_id == candidate_id)
    )
    score = score_result.scalar_one_or_none()

    # Fetch interview questions
    q_result = await db.execute(
        select(InterviewQuestion)
        .where(InterviewQuestion.candidate_id == candidate_id)
        .order_by(InterviewQuestion.question_type, InterviewQuestion.question_order)
    )
    questions = q_result.scalars().all()

    score_detail = None
    if score:
        score_detail = ScoreDetail(
            technical_depth=score.technical_depth,
            project_complexity=score.project_complexity,
            stack_alignment=score.stack_alignment,
            production_experience=score.production_experience,
            learning_velocity=score.learning_velocity,
            documentation_quality=score.documentation_quality,
            domain_relevance=score.domain_relevance,
            communication_clarity=score.communication_clarity,
            composite_score=score.composite_score,
            score_justifications=score.score_justifications or {},
            growth_trajectory=score.growth_trajectory or {},
        )

    return CandidateDetailResponse(
        id=candidate.id,
        name=candidate.name,
        email=candidate.email,
        phone=candidate.phone,
        location=candidate.location,
        resume_filename=candidate.resume_filename,
        overall_score=candidate.overall_score,
        rank=candidate.rank,
        status=candidate.status,
        parsed_data=candidate.parsed_data or {},
        adversarial_flags=candidate.adversarial_flags or {},
        scores=score_detail,
        interview_questions=[
            QuestionDetail(
                id=q.id,
                question_type=q.question_type,
                question_order=q.question_order,
                question_text=q.question_text,
                target_dimension=q.target_dimension,
                target_skill=q.target_skill,
                evaluation_criteria=q.evaluation_criteria or {},
            )
            for q in questions
        ],
        created_at=candidate.created_at,
    )
