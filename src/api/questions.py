"""
Interview Questions API Routes
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import get_db, InterviewQuestion, Candidate
from src.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.get("/questions/{candidate_id}", summary="Get interview questions for a candidate")
async def get_interview_questions(
    candidate_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get personalized interview questions for a shortlisted candidate."""
    # Verify candidate
    cand_result = await db.execute(
        select(Candidate).where(Candidate.id == candidate_id)
    )
    candidate = cand_result.scalar_one_or_none()
    if not candidate:
        raise HTTPException(status_code=404, detail=f"Candidate {candidate_id} not found")

    # Fetch questions
    result = await db.execute(
        select(InterviewQuestion)
        .where(InterviewQuestion.candidate_id == candidate_id)
        .order_by(InterviewQuestion.question_type, InterviewQuestion.question_order)
    )
    questions = result.scalars().all()

    technical = [
        {
            "order": q.question_order,
            "question": q.question_text,
            "target_dimension": q.target_dimension,
            "target_skill": q.target_skill,
            "evaluation_criteria": q.evaluation_criteria,
        }
        for q in questions
        if q.question_type == "technical"
    ]

    situational = [
        {
            "order": q.question_order,
            "question": q.question_text,
            "target_dimension": q.target_dimension,
            "evaluation_criteria": q.evaluation_criteria,
        }
        for q in questions
        if q.question_type == "situational"
    ]

    return {
        "candidate_id": candidate_id,
        "candidate_name": candidate.name,
        "technical_questions": technical,
        "situational_questions": situational,
        "total_questions": len(questions),
    }
