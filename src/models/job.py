"""
Job Description Model
Stores JD text, parsed requirements, and dimension weights.
"""

from sqlalchemy import Column, String, Text, Float
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from src.models.base import Base


class Job(Base):
    __tablename__ = "jobs"

    title = Column(String(500), nullable=False, index=True)
    description = Column(Text, nullable=False)
    company = Column(String(300), nullable=True)

    # Structured parse of JD: required_skills, preferred_skills,
    # experience_range, education_requirements, responsibilities
    parsed_requirements = Column(JSONB, nullable=True, default=dict)

    # Custom weights for the 8 scoring dimensions (default: equal)
    # { "technical_depth": 1.0, "project_complexity": 1.0, ... }
    dimension_weights = Column(
        JSONB,
        nullable=False,
        default=lambda: {
            "technical_depth": 1.0,
            "project_complexity": 1.0,
            "stack_alignment": 1.5,
            "production_experience": 1.2,
            "learning_velocity": 1.0,
            "documentation_quality": 0.6,
            "domain_relevance": 1.0,
            "communication_clarity": 0.6,
        },
    )

    status = Column(
        String(50), nullable=False, default="created"
    )  # created, screening, completed

    # Relationships
    candidates = relationship("Candidate", back_populates="job", lazy="selectin")

    def __repr__(self):
        return f"<Job(id={self.id}, title='{self.title}', status='{self.status}')>"
