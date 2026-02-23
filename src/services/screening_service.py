"""
Screening Service
Orchestrates the full screening pipeline and persists results.
"""

import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.candidate import Candidate
from src.models.score import CandidateScore
from src.models.audit_log import AuditLog
from src.models.interview_question import InterviewQuestion
from src.orchestrator.graph import run_screening_pipeline
from src.utils.file_handler import FileHandler
from src.utils.logging import get_logger

logger = get_logger(__name__)


class ScreeningService:
    """Runs the screening pipeline and persists results to the database."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.file_handler = FileHandler()

    async def run_screening(self, job_id: str, job_description: str, dimension_weights: dict | None = None) -> dict:
        """
        Run the full screening pipeline for a job.

        1. Fetch all uploaded candidates for the job
        2. Prepare local file paths
        3. Run the LangGraph pipeline
        4. Persist all results (scores, rankings, questions, audit logs)
        """
        logger.info("screening_service_start", job_id=job_id)

        # Fetch candidates
        result = await self.db.execute(
            select(Candidate).where(Candidate.job_id == job_id)
        )
        candidates = result.scalars().all()

        if not candidates:
            return {"error": "No candidates uploaded for this job", "job_id": job_id}

        # Get local file paths
        resume_paths = []
        for c in candidates:
            local_path = self.file_handler.get_file_path(c.resume_path)
            resume_paths.append(local_path)

        # Run the pipeline
        final_state = await run_screening_pipeline(
            job_id=job_id,
            job_description=job_description,
            resume_paths=resume_paths,
            dimension_weights=dimension_weights,
        )

        # Persist results
        await self._persist_results(job_id, final_state, candidates)

        return {
            "job_id": job_id,
            "status": final_state.get("status", "completed"),
            "total_candidates": len(candidates),
            "ranked": len(final_state.get("ranked_candidates", [])),
            "errors": final_state.get("errors", []),
        }

    async def _persist_results(self, job_id: str, state: dict, db_candidates: list) -> None:
        """Persist pipeline results to the database."""
        ranked = state.get("ranked_candidates", [])
        questions = state.get("interview_questions", {})

        # Map pipeline candidates to DB candidates by resume_path index
        pipeline_candidates = state.get("candidates", [])

        for ranked_candidate in ranked:
            candidate_id = ranked_candidate.get("candidate_id")

            # Find matching DB candidate (match by name or position)
            db_candidate = None
            for dbc in db_candidates:
                name_match = ranked_candidate.get("name", "").lower() in dbc.name.lower() or dbc.name.lower() in ranked_candidate.get("name", "").lower()
                if name_match:
                    db_candidate = dbc
                    break

            if not db_candidate and db_candidates:
                # Fallback: assign by rank position
                rank_idx = ranked_candidate.get("rank", 1) - 1
                if rank_idx < len(db_candidates):
                    db_candidate = db_candidates[rank_idx]

            if not db_candidate:
                continue

            # Update candidate record
            db_candidate.name = ranked_candidate.get("name", db_candidate.name)
            parsed_data = ranked_candidate.get("parsed_data", {})
            personal_info = parsed_data.get("personal_info", {})
            db_candidate.email = personal_info.get("email", db_candidate.email)
            db_candidate.phone = personal_info.get("phone", db_candidate.phone)
            db_candidate.location = personal_info.get("location", db_candidate.location)
            db_candidate.parsed_data = parsed_data
            db_candidate.adversarial_flags = ranked_candidate.get("adversarial_flags", {})
            db_candidate.overall_score = ranked_candidate.get("hireiq_score", 0.0)
            db_candidate.rank = ranked_candidate.get("rank")
            db_candidate.status = "ranked"

            # Create score record
            dims = ranked_candidate.get("dimensions", {})
            score_data = ranked_candidate.get("score_data", {})

            score = CandidateScore(
                id=str(uuid.uuid4()),
                candidate_id=db_candidate.id,
                job_id=job_id,
                technical_depth=dims.get("technical_depth", 0.0),
                project_complexity=dims.get("project_complexity", 0.0),
                stack_alignment=dims.get("stack_alignment", 0.0),
                production_experience=dims.get("production_experience", 0.0),
                learning_velocity=dims.get("learning_velocity", 0.0),
                documentation_quality=dims.get("documentation_quality", 0.0),
                domain_relevance=dims.get("domain_relevance", 0.0),
                communication_clarity=dims.get("communication_clarity", 0.0),
                score_justifications=score_data.get("justifications", {}),
                growth_trajectory=ranked_candidate.get("growth_trajectory", {}),
                composite_score=ranked_candidate.get("hireiq_score", 0.0),
            )
            self.db.add(score)

            # Create audit log
            audit = AuditLog(
                id=str(uuid.uuid4()),
                candidate_id=db_candidate.id,
                job_id=job_id,
                action="scored_and_ranked",
                agent_name="screening_pipeline",
                reasoning=score_data.get("one_line_assessment", "Pipeline completed"),
                input_summary={"resume_path": db_candidate.resume_path},
                output_data={
                    "hireiq_score": ranked_candidate.get("hireiq_score", 0.0),
                    "rank": ranked_candidate.get("rank"),
                    "dimensions": dims,
                },
                demographic_metadata={
                    "university": self._extract_university(parsed_data),
                    "city": personal_info.get("location", ""),
                    "experience_years": parsed_data.get("total_experience_years", 0),
                    "degree": self._extract_degree(parsed_data),
                },
            )
            self.db.add(audit)

            # Create interview questions
            candidate_questions = questions.get(candidate_id, {})
            for q_type in ["technical_questions", "situational_questions"]:
                for i, q in enumerate(candidate_questions.get(q_type, [])):
                    iq = InterviewQuestion(
                        id=str(uuid.uuid4()),
                        candidate_id=db_candidate.id,
                        job_id=job_id,
                        question_type=q_type.replace("_questions", ""),
                        question_order=i + 1,
                        question_text=q.get("question", ""),
                        target_dimension=q.get("target_dimension", ""),
                        target_skill=q.get("target_skill"),
                        evaluation_criteria={
                            "what_it_tests": q.get("what_it_tests", ""),
                            "strong_answer_includes": q.get("strong_answer_includes", []),
                            "red_flags": q.get("red_flags", []),
                            "difficulty": q.get("difficulty", "medium"),
                        },
                    )
                    self.db.add(iq)

        await self.db.commit()
        logger.info("results_persisted", job_id=job_id, candidates_updated=len(ranked))

    def _extract_university(self, parsed_data: dict) -> str:
        """Extract primary university from education."""
        education = parsed_data.get("education", [])
        if education:
            return education[0].get("institution", "")
        return ""

    def _extract_degree(self, parsed_data: dict) -> str:
        """Extract primary degree from education."""
        education = parsed_data.get("education", [])
        if education:
            return f"{education[0].get('degree', '')} {education[0].get('field', '')}".strip()
        return ""
