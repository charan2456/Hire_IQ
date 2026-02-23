"""
Interview Question Model
Personalized questions generated per candidate.
"""

from sqlalchemy import Column, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from src.models.base import Base


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    candidate_id = Column(
        String(36), ForeignKey("candidates.id"), nullable=False, index=True
    )
    job_id = Column(String(36), ForeignKey("jobs.id"), nullable=False, index=True)

    # Question type: technical or situational
    question_type = Column(
        String(50), nullable=False
    )  # "technical" or "situational"

    # Order within type (1-5 for technical, 1-2 for situational)
    question_order = Column(Integer, nullable=False, default=1)

    # The actual question text
    question_text = Column(Text, nullable=False)

    # What this question probes
    target_dimension = Column(String(100), nullable=False)  # Which weak dimension
    target_skill = Column(String(200), nullable=True)  # Specific skill being probed

    # Expected answer guidance
    # { "strong_answer_includes": [...], "red_flags": [...], "what_it_tests": "..." }
    evaluation_criteria = Column(JSONB, nullable=False, default=dict)

    # Relationships
    candidate = relationship("Candidate", back_populates="interview_questions")

    def __repr__(self):
        return (
            f"<InterviewQuestion(candidate_id={self.candidate_id}, "
            f"type='{self.question_type}', order={self.question_order})>"
        )
