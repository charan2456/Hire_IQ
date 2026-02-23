"""
LangGraph Node Functions
Each function is a node in the screening pipeline graph.
"""

import uuid
from typing import Any

from src.agents.parser_agent import ParserAgent
from src.agents.scorer_agent import ScorerAgent
from src.agents.ranker_agent import RankerAgent
from src.agents.interview_agent import InterviewAgent
from src.tools.jd_parser import JDParser
from src.tools.pdf_parser import ResumeParser
from src.tools.vector_store import VectorStore
from src.orchestrator.state import HireIQState
from src.utils.logging import get_logger

logger = get_logger(__name__)


async def parse_jd_node(state: HireIQState) -> dict:
    """Node 1: Parse the job description into structured requirements."""
    logger.info("node_parse_jd", job_id=state["job_id"])

    jd_parser = JDParser()
    parsed_jd = await jd_parser.parse(state["job_description"])

    return {
        "parsed_jd": parsed_jd,
        "current_step": "parse_resumes",
        "status": "running",
    }


async def parse_resumes_node(state: HireIQState) -> dict:
    """Node 2: Parse all resumes (sequential to manage API rate limits)."""
    logger.info("node_parse_resumes", count=len(state["resume_paths"]))

    parser_agent = ParserAgent()
    candidates = []
    errors = list(state.get("errors", []))
    processed = 0

    for path in state["resume_paths"]:
        try:
            result = await parser_agent.process(path)

            candidate_id = str(uuid.uuid4())
            personal_info = result.get("parsed_data", {}).get("personal_info", {})

            candidates.append({
                "candidate_id": candidate_id,
                "name": personal_info.get("name", f"Candidate_{processed + 1}"),
                "email": personal_info.get("email"),
                "phone": personal_info.get("phone"),
                "location": personal_info.get("location"),
                "resume_path": path,
                "parsed_data": result.get("parsed_data", {}),
                "adversarial_flags": result.get("adversarial_flags", {}),
                "raw_sections": result.get("raw_sections", {}),
                "full_text": result.get("full_text", ""),
                "metadata": result.get("metadata", {}),
            })

            processed += 1
            logger.info("resume_parsed", candidate=personal_info.get("name"), index=processed)

        except Exception as e:
            error_msg = f"Failed to parse {path}: {str(e)}"
            logger.error("resume_parse_failed", path=path, error=str(e))
            errors.append(error_msg)

    return {
        "candidates": candidates,
        "errors": errors,
        "current_step": "score",
        "processed_count": processed,
    }


async def score_candidates_node(state: HireIQState) -> dict:
    """Node 3: Score all parsed candidates across 8 dimensions."""
    logger.info("node_score_candidates", count=len(state["candidates"]))

    scorer_agent = ScorerAgent()
    scored = []
    errors = list(state.get("errors", []))

    for candidate in state["candidates"]:
        try:
            score_result = await scorer_agent.process(
                candidate_data=candidate["parsed_data"],
                jd_text=state["job_description"],
            )

            scored.append({
                **candidate,
                "score_data": score_result,
            })

            logger.info(
                "candidate_scored",
                candidate=candidate["name"],
                assessment=score_result.get("one_line_assessment", ""),
            )

        except Exception as e:
            error_msg = f"Failed to score {candidate['name']}: {str(e)}"
            logger.error("scoring_failed", candidate=candidate["name"], error=str(e))
            errors.append(error_msg)
            scored.append({**candidate, "score_data": {}})

    return {
        "scores": scored,
        "errors": errors,
        "current_step": "rank",
    }


async def rank_candidates_node(state: HireIQState) -> dict:
    """Node 4: Rank all scored candidates and compute HireIQ scores."""
    logger.info("node_rank_candidates", count=len(state["scores"]))

    ranker_agent = RankerAgent()
    ranked = await ranker_agent.process(
        scored_candidates=state["scores"],
        dimension_weights=state.get("dimension_weights"),
    )

    return {
        "ranked_candidates": ranked,
        "current_step": "interview_q",
    }


async def generate_questions_node(state: HireIQState) -> dict:
    """Node 5: Generate interview questions for top N shortlisted candidates."""
    from src.config import get_settings
    settings = get_settings()

    top_n = settings.top_n_shortlist
    shortlisted = state["ranked_candidates"][:top_n]

    logger.info("node_generate_questions", shortlisted=len(shortlisted))

    interview_agent = InterviewAgent()
    questions = {}
    errors = list(state.get("errors", []))

    for candidate in shortlisted:
        try:
            q_result = await interview_agent.process(
                candidate_data=candidate.get("parsed_data", {}),
                score_data=candidate.get("score_data", {}),
                adversarial_flags=candidate.get("adversarial_flags", {}),
                jd_text=state["job_description"],
            )

            questions[candidate["candidate_id"]] = q_result

            logger.info(
                "questions_generated",
                candidate=candidate["name"],
                technical=len(q_result.get("technical_questions", [])),
                situational=len(q_result.get("situational_questions", [])),
            )

        except Exception as e:
            error_msg = f"Failed to generate questions for {candidate['name']}: {str(e)}"
            logger.error("question_gen_failed", candidate=candidate["name"], error=str(e))
            errors.append(error_msg)

    return {
        "interview_questions": questions,
        "errors": errors,
        "current_step": "ingest",
    }


async def ingest_vectors_node(state: HireIQState) -> dict:
    """Node 6: Ingest all resume chunks into ChromaDB for RAG."""
    logger.info("node_ingest_vectors", count=len(state["candidates"]))

    vector_store = VectorStore()
    parser = ResumeParser()
    total_chunks = 0

    for candidate in state["candidates"]:
        try:
            chunks = parser.chunk_for_embedding(
                parsed_resume={
                    "sections": candidate.get("raw_sections", {}),
                    "full_text": candidate.get("full_text", ""),
                },
                candidate_id=candidate["candidate_id"],
                candidate_name=candidate["name"],
            )

            ingested = vector_store.ingest_resume_chunks(chunks)
            total_chunks += ingested

        except Exception as e:
            logger.error("vector_ingest_failed", candidate=candidate["name"], error=str(e))

    logger.info("vector_ingestion_complete", total_chunks=total_chunks)

    return {
        "current_step": "completed",
        "status": "completed",
    }
