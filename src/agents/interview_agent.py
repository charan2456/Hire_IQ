"""
Interview Question Generator
Generates personalized interview questions targeting each candidate's weak spots.
"""

import json

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from src.config import get_settings
from src.utils.logging import get_logger

logger = get_logger(__name__)

INTERVIEW_Q_PROMPT = """You are a senior technical architect designing a personalized interview for a specific candidate.

Your questions must be PERSONALIZED — not generic. They should:
1. Reference the candidate's SPECIFIC experience and claims
2. Target their WEAK dimensions (scored below 6/10)
3. Probe unvalidated skills flagged by adversarial detection
4. Test genuine depth vs surface-level knowledge
5. Include situational questions based on their career stage

Candidate Profile:
- Name: {candidate_name}
- Experience: {experience_summary}
- Weak Dimensions: {weak_dimensions}
- Unvalidated/Flagged Skills: {flagged_skills}
- Key Concerns: {concerns}
- Score Summary: {score_summary}

Job Description Context:
{jd_summary}

Generate exactly 5 technical questions and 2 situational questions.

Return ONLY valid JSON:
```json
{{
    "technical_questions": [
        {{
            "question": "<the question, referencing their specific experience>",
            "target_dimension": "<which dimension this probes>",
            "target_skill": "<specific skill being tested>",
            "what_it_tests": "<what you're trying to assess>",
            "strong_answer_includes": ["<elements of a good answer>"],
            "red_flags": ["<signs of a weak answer>"],
            "difficulty": "<easy|medium|hard>"
        }}
    ],
    "situational_questions": [
        {{
            "question": "<situational/behavioral question based on their career stage>",
            "target_dimension": "<dimension being assessed>",
            "target_skill": null,
            "what_it_tests": "<judgment, leadership, or collaboration aspect>",
            "strong_answer_includes": ["<elements of a good answer>"],
            "red_flags": ["<signs of a weak answer>"],
            "difficulty": "<medium|hard>"
        }}
    ]
}}
```
"""


class InterviewAgent:
    """
    Generates personalized interview questions for shortlisted candidates.
    Questions target specific weak spots — not generic templates.
    """

    def __init__(self):
        settings = get_settings()
        self.llm = ChatGoogleGenerativeAI(
            model=settings.llm_model,
            google_api_key=settings.google_api_key,
            temperature=0.4,  # Slightly higher for creative questions
        )

    async def process(
        self,
        candidate_data: dict,
        score_data: dict,
        adversarial_flags: dict,
        jd_text: str,
    ) -> dict:
        """
        Generate personalized interview questions for a candidate.

        Args:
            candidate_data: Parsed resume JSON
            score_data: Scoring results from ScorerAgent
            adversarial_flags: Adversarial detection results
            jd_text: Job description text

        Returns:
            Dict with technical_questions and situational_questions
        """
        candidate_name = candidate_data.get("personal_info", {}).get("name", "Unknown")
        logger.info("interview_agent_start", candidate=candidate_name)

        # Identify weak dimensions (below 6/10)
        dimensions = score_data.get("dimensions", {})
        weak_dims = {
            dim: score for dim, score in dimensions.items() if score < 6.0
        }

        # Build experience summary
        experience = candidate_data.get("experience", [])
        exp_summary = "\n".join(
            f"- {e.get('role', 'Role')} at {e.get('company', 'Company')} "
            f"({e.get('duration_months', 0)} months): {', '.join(e.get('technologies', []))}"
            for e in experience[:5]  # Top 5 roles
        )

        # Score summary
        score_summary = "\n".join(
            f"- {dim.replace('_', ' ').title()}: {score}/10"
            for dim, score in dimensions.items()
        )

        try:
            prompt = INTERVIEW_Q_PROMPT.format(
                candidate_name=candidate_name,
                experience_summary=exp_summary or "No experience data available",
                weak_dimensions=json.dumps(weak_dims) if weak_dims else "No weak dimensions (all >= 6/10)",
                flagged_skills=json.dumps(adversarial_flags.get("flagged_skills", [])),
                concerns=json.dumps(score_data.get("concerns", [])),
                score_summary=score_summary,
                jd_summary=jd_text[:2000],
            )

            messages = [
                SystemMessage(
                    content="You are a senior technical architect. Generate highly "
                    "personalized interview questions. Every question must reference "
                    "something SPECIFIC from the candidate's resume. "
                    "Return ONLY valid JSON."
                ),
                HumanMessage(content=prompt),
            ]

            response = await self.llm.ainvoke(messages)
            result = self._parse_response(response.content)

            logger.info(
                "interview_agent_complete",
                candidate=candidate_name,
                technical_qs=len(result.get("technical_questions", [])),
                situational_qs=len(result.get("situational_questions", [])),
            )

            return result

        except Exception as e:
            logger.error("interview_agent_failed", error=str(e))
            return {
                "technical_questions": [],
                "situational_questions": [],
                "error": str(e),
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
