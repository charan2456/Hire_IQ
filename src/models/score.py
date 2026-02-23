"""
Candidate Score Model
Stores 8-dimension scores with chain-of-thought justifications.
"""

from sqlalchemy import Column, Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from src.models.base import Base


class CandidateScore(Base):
    __tablename__ = "candidate_scores"

    candidate_id = Column(
        String(36), ForeignKey("candidates.id"), nullable=False, index=True
    )
    job_id = Column(String(36), ForeignKey("jobs.id"), nullable=False, index=True)

    # --- 8 Scoring Dimensions (0-10 each) ---
    technical_depth = Column(Float, nullable=False, default=0.0)
    project_complexity = Column(Float, nullable=False, default=0.0)
    stack_alignment = Column(Float, nullable=False, default=0.0)
    production_experience = Column(Float, nullable=False, default=0.0)
    learning_velocity = Column(Float, nullable=False, default=0.0)
    documentation_quality = Column(Float, nullable=False, default=0.0)
    domain_relevance = Column(Float, nullable=False, default=0.0)
    communication_clarity = Column(Float, nullable=False, default=0.0)

    # Chain-of-thought justifications for each dimension
    # { "technical_depth": "Score: 8/10. The candidate demonstrates...",  ... }
    score_justifications = Column(JSONB, nullable=False, default=dict)

    # Growth trajectory analysis
    # { "trajectory": "accelerating", "velocity_score": 8.5,
    #   "key_transitions": [...], "predicted_growth": "...", "evidence": [...] }
    growth_trajectory = Column(JSONB, nullable=True, default=dict)

    # Composite HireIQ score (weighted)
    composite_score = Column(Float, nullable=False, default=0.0)

    # Relationships
    candidate = relationship("Candidate", back_populates="scores")

    @property
    def dimension_scores(self) -> dict:
        """Return all 8 dimensions as a dict for radar charts."""
        return {
            "Technical Depth": self.technical_depth,
            "Project Complexity": self.project_complexity,
            "Stack Alignment": self.stack_alignment,
            "Production Experience": self.production_experience,
            "Learning Velocity": self.learning_velocity,
            "Documentation Quality": self.documentation_quality,
            "Domain Relevance": self.domain_relevance,
            "Communication Clarity": self.communication_clarity,
        }

    def __repr__(self):
        return (
            f"<CandidateScore(candidate_id={self.candidate_id}, "
            f"composite={self.composite_score:.2f})>"
        )
