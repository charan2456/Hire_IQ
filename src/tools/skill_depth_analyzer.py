"""
Skill Depth Analyzer
Distinguishes "mentioned Python" from "built production async FastAPI services."
Analyzes depth signals across multiple evidence dimensions.
"""

import json

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from src.config import get_settings
from src.utils.logging import get_logger

logger = get_logger(__name__)

SKILL_DEPTH_PROMPT = """You are a senior technical interviewer analyzing a candidate's DEPTH of experience—not just breadth.

For each skill in the candidate's profile, assess TRUE DEPTH by examining these signals:
1. **Production Usage**: Did they use this in production, or just tutorials/side projects?
2. **Architecture vs Consumption**: Did they architect/design systems, or just use libraries?
3. **Complexity of Use Cases**: Toy CRUD app vs distributed system with millions of users?
4. **Duration & Frequency**: How long and in how many roles did they use this?
5. **Specificity**: Do they mention specific versions, configs, optimizations, or just "used X"?
6. **Outcomes**: Did they quantify results? (e.g., "reduced latency by 40%")

Given the JOB DESCRIPTION and CANDIDATE DATA below, score each of the 8 dimensions on a 0-10 scale.

SCORING RUBRIC:
- 0-2: No evidence or only listed as a skill
- 3-4: Basic usage, tutorials, academic projects
- 5-6: Moderate professional usage, some production work
- 7-8: Strong production experience, clear depth
- 9-10: Expert level, architecture decisions, optimization, scale

Return ONLY valid JSON:
```json
{{
    "technical_depth": {{
        "score": <float 0-10>,
        "justification": "<2-3 sentences with specific evidence from the resume>"
    }},
    "project_complexity": {{
        "score": <float 0-10>,
        "justification": "<2-3 sentences>"
    }},
    "stack_alignment": {{
        "score": <float 0-10>,
        "justification": "<2-3 sentences comparing resume stack to JD requirements>"
    }},
    "production_experience": {{
        "score": <float 0-10>,
        "justification": "<2-3 sentences about real-world deployment evidence>"
    }},
    "learning_velocity": {{
        "score": <float 0-10>,
        "justification": "<2-3 sentences about how fast they pick up new tech>"
    }},
    "documentation_quality": {{
        "score": <float 0-10>,
        "justification": "<2-3 sentences about resume clarity and articulation>"
    }},
    "domain_relevance": {{
        "score": <float 0-10>,
        "justification": "<2-3 sentences about domain match with JD>"
    }},
    "communication_clarity": {{
        "score": <float 0-10>,
        "justification": "<2-3 sentences about how well they explain their work>"
    }},
    "key_strengths": ["<top 3 standout qualities>"],
    "concerns": ["<top 3 concerns or gaps>"],
    "one_line_assessment": "<single sentence summary of this candidate>"
}}
```

JOB DESCRIPTION:
{jd_text}

CANDIDATE PARSED DATA:
{candidate_data}
"""


class SkillDepthAnalyzer:
    """Analyzes skill depth across 8 dimensions using chain-of-thought reasoning."""

    def __init__(self):
        settings = get_settings()
        self.llm = ChatGoogleGenerativeAI(
            model=settings.llm_model,
            google_api_key=settings.google_api_key,
            temperature=0.2,
        )

    async def analyze(self, candidate_data: dict, jd_text: str) -> dict:
        """
        Score a candidate across 8 dimensions with justifications.

        Args:
            candidate_data: Parsed resume JSON from Parser Agent
            jd_text: Raw job description text

        Returns:
            8-dimension scores with justifications
        """
        logger.info("analyzing_skill_depth", candidate=candidate_data.get("personal_info", {}).get("name", "unknown"))

        try:
            prompt = SKILL_DEPTH_PROMPT.format(
                jd_text=jd_text[:3000],
                candidate_data=json.dumps(candidate_data, indent=2)[:6000],
            )

            messages = [
                SystemMessage(
                    content="You are a rigorous technical evaluator. "
                    "A score of 7+ means genuinely impressive evidence. "
                    "A 4 or below means concerning gaps. Be HONEST, not generous. "
                    "Return ONLY valid JSON."
                ),
                HumanMessage(content=prompt),
            ]

            response = await self.llm.ainvoke(messages)
            result = self._parse_response(response.content)

            logger.info(
                "skill_depth_complete",
                scores={
                    k: v.get("score", 0)
                    for k, v in result.items()
                    if isinstance(v, dict) and "score" in v
                },
            )
            return result

        except Exception as e:
            logger.error("skill_depth_analysis_failed", error=str(e))
            return self._default_scores(str(e))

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

    def _default_scores(self, error_msg: str) -> dict:
        """Return default scores on failure."""
        default = {"score": 0.0, "justification": f"Analysis failed: {error_msg}"}
        return {
            "technical_depth": default.copy(),
            "project_complexity": default.copy(),
            "stack_alignment": default.copy(),
            "production_experience": default.copy(),
            "learning_velocity": default.copy(),
            "documentation_quality": default.copy(),
            "domain_relevance": default.copy(),
            "communication_clarity": default.copy(),
            "key_strengths": [],
            "concerns": [f"Analysis failed: {error_msg}"],
            "one_line_assessment": "Could not be evaluated.",
        }
