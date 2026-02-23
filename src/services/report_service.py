"""
Report Service
Generates bias audit reports with demographic analysis and fairness metrics.
"""

import statistics
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.candidate import Candidate
from src.models.audit_log import AuditLog
from src.models.job import Job
from src.utils.logging import get_logger

logger = get_logger(__name__)


class ReportService:
    """Generates bias audit reports for hiring transparency."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def generate_bias_report(self, job_id: str) -> dict:
        """
        Generate a full bias audit report.

        Analyzes score distributions by university, location, experience level,
        and degree. Computes fairness metrics.
        """
        logger.info("generating_bias_report", job_id=job_id)

        # Fetch job
        job_result = await self.db.execute(select(Job).where(Job.id == job_id))
        job = job_result.scalar_one_or_none()

        # Fetch candidates with scores
        result = await self.db.execute(
            select(Candidate)
            .where(Candidate.job_id == job_id)
            .where(Candidate.overall_score.isnot(None))
        )
        candidates = result.scalars().all()

        if not candidates:
            return {"error": "No scored candidates found", "job_id": job_id}

        # Fetch audit logs
        audit_result = await self.db.execute(
            select(AuditLog)
            .where(AuditLog.job_id == job_id)
            .order_by(AuditLog.created_at.desc())
            .limit(100)
        )
        audit_logs = audit_result.scalars().all()

        # Build distributions
        by_university = self._build_distribution(candidates, "university")
        by_location = self._build_distribution(candidates, "location")
        by_experience = self._build_experience_distribution(candidates)
        by_degree = self._build_distribution(candidates, "degree")

        # Compute fairness metrics
        all_scores = [c.overall_score for c in candidates if c.overall_score]
        fairness = self._compute_fairness_metrics(by_university)

        report = {
            "job_id": job_id,
            "job_title": job.title if job else "Unknown",
            "total_candidates": len(candidates),
            "by_university": by_university,
            "by_location": by_location,
            "by_experience_level": by_experience,
            "by_degree": by_degree,
            "score_range": {
                "min": min(all_scores) if all_scores else 0,
                "max": max(all_scores) if all_scores else 0,
                "mean": round(statistics.mean(all_scores), 2) if all_scores else 0,
                "median": round(statistics.median(all_scores), 2) if all_scores else 0,
            },
            "demographic_parity_diff": fairness.get("demographic_parity_diff", 0),
            "equal_opportunity_diff": fairness.get("equal_opportunity_diff", 0),
            "decision_trail": [
                {
                    "candidate_id": a.candidate_id,
                    "action": a.action,
                    "agent": a.agent_name,
                    "reasoning": a.reasoning[:300],
                    "demographic": a.demographic_metadata,
                    "timestamp": a.created_at.isoformat() if a.created_at else "",
                }
                for a in audit_logs[:50]
            ],
        }

        logger.info(
            "bias_report_generated",
            job_id=job_id,
            total_candidates=len(candidates),
            university_groups=len(by_university),
        )
        return report

    def _build_distribution(self, candidates: list, dimension: str) -> list[dict]:
        """Build score distribution by a demographic dimension."""
        groups = defaultdict(list)

        for c in candidates:
            if c.overall_score is None:
                continue

            # Extract dimension value from parsed data
            parsed = c.parsed_data or {}
            education = parsed.get("education", [])
            personal = parsed.get("personal_info", {})

            if dimension == "university":
                key = education[0].get("institution", "Unknown") if education else "Unknown"
            elif dimension == "location":
                key = personal.get("location", c.location or "Unknown")
            elif dimension == "degree":
                key = (
                    f"{education[0].get('degree', '')} {education[0].get('field', '')}".strip()
                    if education
                    else "Unknown"
                )
            else:
                key = "Unknown"

            groups[key].append(c.overall_score)

        distributions = []
        for group_name, scores in groups.items():
            if not scores:
                continue
            distributions.append({
                "group_name": group_name or "Unknown",
                "count": len(scores),
                "mean_score": round(statistics.mean(scores), 2),
                "median_score": round(statistics.median(scores), 2),
                "std_dev": round(statistics.stdev(scores), 2) if len(scores) > 1 else 0.0,
                "min_score": min(scores),
                "max_score": max(scores),
            })

        return sorted(distributions, key=lambda x: x["mean_score"], reverse=True)

    def _build_experience_distribution(self, candidates: list) -> list[dict]:
        """Build distribution by experience level."""
        groups = defaultdict(list)

        for c in candidates:
            if c.overall_score is None:
                continue
            total_exp = (c.parsed_data or {}).get("total_experience_years", 0)
            if total_exp <= 1:
                level = "Entry (0-1 years)"
            elif total_exp <= 3:
                level = "Junior (1-3 years)"
            elif total_exp <= 5:
                level = "Mid (3-5 years)"
            elif total_exp <= 8:
                level = "Senior (5-8 years)"
            else:
                level = "Staff+ (8+ years)"
            groups[level].append(c.overall_score)

        distributions = []
        for level, scores in groups.items():
            distributions.append({
                "group_name": level,
                "count": len(scores),
                "mean_score": round(statistics.mean(scores), 2),
                "median_score": round(statistics.median(scores), 2),
                "std_dev": round(statistics.stdev(scores), 2) if len(scores) > 1 else 0.0,
                "min_score": min(scores),
                "max_score": max(scores),
            })

        return distributions

    def _compute_fairness_metrics(self, distributions: list[dict]) -> dict:
        """Compute demographic parity and equal opportunity differences."""
        if not distributions or len(distributions) < 2:
            return {"demographic_parity_diff": 0.0, "equal_opportunity_diff": 0.0}

        means = [d["mean_score"] for d in distributions]
        demographic_parity_diff = round(max(means) - min(means), 2)

        # Equal opportunity: difference in selection rates (top 50%)
        # Simplified: difference in proportion of candidates above median
        overall_median = statistics.median(means) if means else 5.0
        selection_rates = []
        for d in distributions:
            if d["count"] > 0:
                above_median = 1 if d["mean_score"] >= overall_median else 0
                selection_rates.append(above_median)

        equal_opportunity_diff = (
            round(max(selection_rates) - min(selection_rates), 2)
            if selection_rates
            else 0.0
        )

        return {
            "demographic_parity_diff": demographic_parity_diff,
            "equal_opportunity_diff": equal_opportunity_diff,
        }
