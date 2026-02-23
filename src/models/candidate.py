"""
Candidate Model
Stores candidate metadata, parsed resume data, adversarial flags, and status.
"""

from sqlalchemy import Column, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from src.models.base import Base


class Candidate(Base):
    __tablename__ = "candidates"

    job_id = Column(String(36), ForeignKey("jobs.id"), nullable=False, index=True)
    name = Column(String(300), nullable=False)
    email = Column(String(300), nullable=True)
    phone = Column(String(50), nullable=True)
    location = Column(String(300), nullable=True)

    # File storage
    resume_path = Column(String(1000), nullable=False)  # S3 key or local path
    resume_filename = Column(String(500), nullable=False)

    # Full parsed resume JSON (from Parser Agent)
    parsed_data = Column(JSONB, nullable=True, default=dict)

    # Adversarial detection results
    adversarial_flags = Column(
        JSONB,
        nullable=True,
        default=lambda: {
            "ai_generation_score": 0.0,
            "keyword_stuffing_flags": [],
            "overall_authenticity": 1.0,
            "flagged_skills": [],
            "confidence": 0.0,
        },
    )

    # Scoring
    overall_score = Column(Float, nullable=True)  # HireIQ composite score
    rank = Column(Integer, nullable=True)

    # Pipeline status
    status = Column(
        String(50), nullable=False, default="uploaded"
    )  # uploaded, parsing, parsed, scoring, scored, ranked, error

    error_message = Column(Text, nullable=True)

    # Relationships
    job = relationship("Job", back_populates="candidates")
    scores = relationship("CandidateScore", back_populates="candidate", lazy="selectin")
    interview_questions = relationship(
        "InterviewQuestion", back_populates="candidate", lazy="selectin"
    )
    audit_logs = relationship("AuditLog", back_populates="candidate", lazy="selectin")

    def __repr__(self):
        return f"<Candidate(id={self.id}, name='{self.name}', score={self.overall_score})>"
