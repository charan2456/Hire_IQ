"""
LangGraph Orchestrator State
TypedDict defining the shared state flowing through the screening pipeline.
"""

from typing import TypedDict, Optional


class HireIQState(TypedDict):
    """State that flows through the LangGraph screening pipeline."""

    # --- Input ---
    job_id: str
    job_description: str
    parsed_jd: dict
    resume_paths: list[str]  # List of local file paths to process
    dimension_weights: dict  # JD-specific scoring weights

    # --- Pipeline Progress ---
    candidates: list[dict]  # Parsed resume JSONs
    scores: list[dict]  # Scored candidates
    ranked_candidates: list[dict]  # Final ranked list
    interview_questions: dict  # { candidate_id: questions }

    # --- Metadata ---
    errors: list[str]  # Errors encountered
    current_step: str  # parse_jd | parse_resumes | score | rank | interview_q | ingest
    status: str  # running | completed | failed
    total_resumes: int
    processed_count: int
