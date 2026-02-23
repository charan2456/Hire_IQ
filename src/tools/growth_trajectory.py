"""
Growth Trajectory Analyzer
Analyzes the arc of a candidate's experience to detect acceleration or stagnation.
"""

import json

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from src.config import get_settings
from src.utils.logging import get_logger

logger = get_logger(__name__)

GROWTH_TRAJECTORY_PROMPT = """You are a career trajectory analyst. Analyze this candidate's experience arc to determine their GROWTH PATTERN.

Key signals to evaluate:
1. **Role Progression**: Junior → Mid → Senior? Or lateral moves?
2. **Complexity Escalation**: Did their projects get more complex over time?
3. **Technology Evolution**: Are they adopting newer, harder technologies?
4. **Responsibility Growth**: Individual contributor → team lead → architect?
5. **Speed of Transitions**: How quickly did they level up?
6. **Notable Leaps**: Any impressive jumps (e.g., basic ML → production LLM agents in 6 months)?

A fast-moving fresher who shows rapid acceleration often beats a stagnant mid-level who's been doing the same work for 3 years.

Return ONLY valid JSON:
```json
{{
    "trajectory": "<accelerating|steady|plateauing|declining>",
    "velocity_score": <float 0-10>,
    "key_transitions": [
        {{
            "from": "<previous level/role/tech>",
            "to": "<new level/role/tech>",
            "timeframe": "<how long this transition took>",
            "significance": "<why this matters>"
        }}
    ],
    "acceleration_evidence": ["<specific evidence of speed of growth>"],
    "stagnation_signals": ["<any signs of plateau>"],
    "predicted_trajectory": "<where they'll be in 1-2 years at current pace>",
    "growth_summary": "<2-3 sentence assessment of their growth pattern>"
}}
```

CANDIDATE EXPERIENCE TIMELINE:
{experience_data}
"""


class GrowthTrajectoryAnalyzer:
    """Analyzes career growth trajectory from experience timeline."""

    def __init__(self):
        settings = get_settings()
        self.llm = ChatGoogleGenerativeAI(
            model=settings.llm_model,
            google_api_key=settings.google_api_key,
            temperature=0.2,
        )

    async def analyze(self, candidate_data: dict) -> dict:
        """
        Analyze a candidate's growth trajectory.

        Args:
            candidate_data: Parsed resume JSON

        Returns:
            Growth trajectory analysis with velocity score
        """
        experience = candidate_data.get("experience", [])
        projects = candidate_data.get("projects", [])
        education = candidate_data.get("education", [])

        experience_data = {
            "experience": experience,
            "projects": projects,
            "education": education,
        }

        try:
            prompt = GROWTH_TRAJECTORY_PROMPT.format(
                experience_data=json.dumps(experience_data, indent=2)[:5000]
            )

            messages = [
                SystemMessage(
                    content="You are a career trajectory analyst. Return ONLY valid JSON."
                ),
                HumanMessage(content=prompt),
            ]

            response = await self.llm.ainvoke(messages)
            result = self._parse_response(response.content)

            logger.info(
                "growth_trajectory_analyzed",
                trajectory=result.get("trajectory", "unknown"),
                velocity=result.get("velocity_score", 0),
            )
            return result

        except Exception as e:
            logger.error("growth_trajectory_failed", error=str(e))
            return {
                "trajectory": "unknown",
                "velocity_score": 5.0,
                "key_transitions": [],
                "acceleration_evidence": [],
                "stagnation_signals": [],
                "predicted_trajectory": "Unable to analyze",
                "growth_summary": f"Analysis failed: {str(e)}",
            }

    def _parse_response(self, response_text: str) -> dict:
        """Parse LLM JSON response."""
        text = response_text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        if text.startswith("json"):
            text = text[4:].strip()
        return json.loads(text)
