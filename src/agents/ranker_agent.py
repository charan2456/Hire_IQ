"""
Ranker Agent
Applies JD-specific weights, computes HireIQ composite score,
generates growth trajectory, and produces final ranked shortlist.
"""

from src.tools.growth_trajectory import GrowthTrajectoryAnalyzer
from src.utils.logging import get_logger

logger = get_logger(__name__)

# Default dimension weights (can be overridden per JD)
DEFAULT_WEIGHTS = {
    "technical_depth": 1.0,
    "project_complexity": 1.0,
    "stack_alignment": 1.5,
    "production_experience": 1.2,
    "learning_velocity": 1.0,
    "documentation_quality": 0.6,
    "domain_relevance": 1.0,
    "communication_clarity": 0.6,
}


class RankerAgent:
    """
    Computes HireIQ composite scores, growth trajectories,
    and produces the final ranked shortlist.
    """

    def __init__(self):
        self.growth_analyzer = GrowthTrajectoryAnalyzer()

    async def process(
        self,
        scored_candidates: list[dict],
        dimension_weights: dict | None = None,
    ) -> list[dict]:
        """
        Rank all scored candidates.

        Args:
            scored_candidates: List of dicts with candidate data + scores
            dimension_weights: JD-specific dimension weights (optional)

        Returns:
            Ranked list with HireIQ scores and growth trajectories
        """
        weights = dimension_weights or DEFAULT_WEIGHTS

        logger.info(
            "ranker_agent_start",
            num_candidates=len(scored_candidates),
            weights=weights,
        )

        ranked_candidates = []

        for candidate in scored_candidates:
            try:
                # 1. Compute weighted composite score
                dimensions = candidate.get("score_data", {}).get("dimensions", {})
                composite = self._compute_composite(dimensions, weights)

                # 2. Analyze growth trajectory
                parsed_data = candidate.get("parsed_data", {})
                growth = await self.growth_analyzer.analyze(parsed_data)

                # 3. Apply growth bonus / adversarial penalty
                growth_bonus = float(growth.get("velocity_score", 5.0)) * 0.15
                authenticity = candidate.get("adversarial_flags", {}).get("overall_authenticity", 1.0)
                adversarial_penalty = (1 - float(authenticity)) * -2.0

                hireiq_score = round(
                    max(0, min(10, composite + growth_bonus + adversarial_penalty)), 2
                )

                ranked_candidates.append(
                    {
                        "candidate_id": candidate.get("candidate_id"),
                        "name": candidate.get("name", "Unknown"),
                        "hireiq_score": hireiq_score,
                        "composite_score": round(composite, 2),
                        "growth_bonus": round(growth_bonus, 2),
                        "adversarial_penalty": round(adversarial_penalty, 2),
                        "growth_trajectory": growth,
                        "dimensions": dimensions,
                        "score_data": candidate.get("score_data", {}),
                        "parsed_data": parsed_data,
                        "adversarial_flags": candidate.get("adversarial_flags", {}),
                    }
                )

            except Exception as e:
                logger.error(
                    "ranking_failed_for_candidate",
                    candidate=candidate.get("name", "unknown"),
                    error=str(e),
                )
                ranked_candidates.append(
                    {
                        "candidate_id": candidate.get("candidate_id"),
                        "name": candidate.get("name", "Unknown"),
                        "hireiq_score": 0.0,
                        "error": str(e),
                    }
                )

        # Sort by HireIQ score (highest first)
        ranked_candidates.sort(key=lambda x: x.get("hireiq_score", 0), reverse=True)

        # Assign ranks
        for i, candidate in enumerate(ranked_candidates):
            candidate["rank"] = i + 1

        logger.info(
            "ranker_agent_complete",
            num_ranked=len(ranked_candidates),
            top_score=ranked_candidates[0]["hireiq_score"] if ranked_candidates else 0,
        )

        return ranked_candidates

    def _compute_composite(self, dimensions: dict, weights: dict) -> float:
        """
        Compute weighted average composite score.

        Formula: Σ(dimension_score × weight) / Σ(weights)
        """
        total_weighted = 0.0
        total_weight = 0.0

        for dim_name, weight in weights.items():
            score = float(dimensions.get(dim_name, 0.0))
            total_weighted += score * weight
            total_weight += weight

        if total_weight == 0:
            return 0.0

        return total_weighted / total_weight
