"""
Audit Log Model
Full transparency: every scoring decision logged with reasoning.
"""

from sqlalchemy import Column, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from src.models.base import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    candidate_id = Column(
        String(36), ForeignKey("candidates.id"), nullable=False, index=True
    )
    job_id = Column(String(36), ForeignKey("jobs.id"), nullable=False, index=True)

    # What happened
    action = Column(
        String(100), nullable=False, index=True
    )  # parsed, scored, ranked, flagged, questioned

    # Which agent made the decision
    agent_name = Column(
        String(100), nullable=False
    )  # parser_agent, scorer_agent, ranker_agent, interview_agent

    # Full chain-of-thought reasoning
    reasoning = Column(Text, nullable=False)

    # What the agent received as input (summary, not raw data)
    input_summary = Column(JSONB, nullable=True, default=dict)

    # What the agent produced
    output_data = Column(JSONB, nullable=True, default=dict)

    # Demographic metadata extracted for bias analysis
    # { "university": "...", "city": "...", "years_experience": 5, "degree": "..." }
    demographic_metadata = Column(JSONB, nullable=True, default=dict)

    # Relationships
    candidate = relationship("Candidate", back_populates="audit_logs")

    def __repr__(self):
        return (
            f"<AuditLog(candidate_id={self.candidate_id}, "
            f"action='{self.action}', agent='{self.agent_name}')>"
        )
