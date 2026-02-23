"""
LangGraph Screening Pipeline
Main graph definition: parse_jd → parse_resumes → score → rank → interview_q → ingest
"""

from langgraph.graph import StateGraph, START, END

from src.orchestrator.state import HireIQState
from src.orchestrator.nodes import (
    parse_jd_node,
    parse_resumes_node,
    score_candidates_node,
    rank_candidates_node,
    generate_questions_node,
    ingest_vectors_node,
)
from src.utils.logging import get_logger

logger = get_logger(__name__)


def build_screening_graph():
    """
    Build the LangGraph screening pipeline.

    Flow:
        START → parse_jd → parse_resumes → score_candidates →
        rank_candidates → generate_questions → ingest_vectors → END
    """
    graph = StateGraph(HireIQState)

    # Add nodes
    graph.add_node("parse_jd", parse_jd_node)
    graph.add_node("parse_resumes", parse_resumes_node)
    graph.add_node("score_candidates", score_candidates_node)
    graph.add_node("rank_candidates", rank_candidates_node)
    graph.add_node("generate_questions", generate_questions_node)
    graph.add_node("ingest_vectors", ingest_vectors_node)

    # Define edges (linear pipeline)
    graph.add_edge(START, "parse_jd")
    graph.add_edge("parse_jd", "parse_resumes")
    graph.add_edge("parse_resumes", "score_candidates")
    graph.add_edge("score_candidates", "rank_candidates")
    graph.add_edge("rank_candidates", "generate_questions")
    graph.add_edge("generate_questions", "ingest_vectors")
    graph.add_edge("ingest_vectors", END)

    compiled = graph.compile()
    logger.info("screening_graph_built")
    return compiled


async def run_screening_pipeline(
    job_id: str,
    job_description: str,
    resume_paths: list[str],
    dimension_weights: dict | None = None,
) -> HireIQState:
    """
    Run the full screening pipeline.

    Args:
        job_id: Job identifier
        job_description: Raw JD text
        resume_paths: List of local paths to resume files
        dimension_weights: Optional custom dimension weights

    Returns:
        Final pipeline state with ranked candidates and interview questions
    """
    logger.info(
        "screening_pipeline_start",
        job_id=job_id,
        num_resumes=len(resume_paths),
    )

    graph = build_screening_graph()

    initial_state: HireIQState = {
        "job_id": job_id,
        "job_description": job_description,
        "parsed_jd": {},
        "resume_paths": resume_paths,
        "dimension_weights": dimension_weights or {},
        "candidates": [],
        "scores": [],
        "ranked_candidates": [],
        "interview_questions": {},
        "errors": [],
        "current_step": "parse_jd",
        "status": "running",
        "total_resumes": len(resume_paths),
        "processed_count": 0,
    }

    # Run the graph
    final_state = await graph.ainvoke(initial_state)

    logger.info(
        "screening_pipeline_complete",
        job_id=job_id,
        status=final_state.get("status"),
        ranked=len(final_state.get("ranked_candidates", [])),
        errors=len(final_state.get("errors", [])),
    )

    return final_state
