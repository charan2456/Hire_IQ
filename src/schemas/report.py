"""
Pydantic Schemas for Reports
"""

from pydantic import BaseModel


class BiasDistribution(BaseModel):
    """Score distribution for a demographic group."""

    group_name: str
    count: int
    mean_score: float
    median_score: float
    std_dev: float
    min_score: float
    max_score: float


class BiasAuditReport(BaseModel):
    """Response: Full bias audit report."""

    job_id: str
    job_title: str
    total_candidates: int

    # Score distributions by various demographics
    by_university: list[BiasDistribution]
    by_location: list[BiasDistribution]
    by_experience_level: list[BiasDistribution]
    by_degree: list[BiasDistribution]

    # Fairness metrics
    score_range: dict  # { "min": 0, "max": 10, "mean": 6.5 }
    demographic_parity_diff: float  # Max gap between group means
    equal_opportunity_diff: float  # Gap in selection rates

    # Decision audit trail
    decision_trail: list[dict]  # Recent audit log entries
