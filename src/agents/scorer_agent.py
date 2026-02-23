"""
Scorer Agent
Scores candidates across 8 dimensions with chain-of-thought justifications.
"""

from src.tools.skill_depth_analyzer import SkillDepthAnalyzer
from src.utils.logging import get_logger

logger = get_logger(__name__)


class ScorerAgent:
    """
    Takes parsed resume + JD and scores across 8 dimensions.
    Every score includes a written chain-of-thought justification.
    """

    def __init__(self):
        self.analyzer = SkillDepthAnalyzer()

    async def process(self, candidate_data: dict, jd_text: str) -> dict:
        """
        Score a candidate across 8 dimensions.

        Args:
            candidate_data: Parsed resume JSON from ParserAgent
            jd_text: Raw job description text

        Returns:
            Scoring results with 8 dimension scores, justifications, strengths, concerns
        """
        logger.info(
            "scorer_agent_start",
            candidate=candidate_data.get("personal_info", {}).get("name", "unknown"),
        )

        # Run the skill depth analysis
        scores = await self.analyzer.analyze(candidate_data, jd_text)

        # Extract dimension scores and justifications
        dimensions = {}
        justifications = {}

        dimension_names = [
            "technical_depth",
            "project_complexity",
            "stack_alignment",
            "production_experience",
            "learning_velocity",
            "documentation_quality",
            "domain_relevance",
            "communication_clarity",
        ]

        for dim in dimension_names:
            dim_data = scores.get(dim, {})
            if isinstance(dim_data, dict):
                dimensions[dim] = float(dim_data.get("score", 0.0))
                justifications[dim] = dim_data.get("justification", "No justification available.")
            else:
                dimensions[dim] = float(dim_data) if dim_data else 0.0
                justifications[dim] = "Score provided without detailed justification."

        result = {
            "dimensions": dimensions,
            "justifications": justifications,
            "key_strengths": scores.get("key_strengths", []),
            "concerns": scores.get("concerns", []),
            "one_line_assessment": scores.get("one_line_assessment", ""),
        }

        logger.info(
            "scorer_agent_complete",
            candidate=candidate_data.get("personal_info", {}).get("name", "unknown"),
            scores=dimensions,
        )

        return result
