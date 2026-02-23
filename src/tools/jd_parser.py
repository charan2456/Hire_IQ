"""
Job Description Parser Tool
Extracts structured requirements from a JD for scoring alignment.
"""

import json

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from src.config import get_settings
from src.utils.logging import get_logger

logger = get_logger(__name__)

JD_PARSE_PROMPT = """Parse the following Job Description and extract structured requirements.

Return ONLY valid JSON:
```json
{{
    "title": "<job title>",
    "seniority_level": "<junior|mid|senior|lead|principal|staff>",
    "required_skills": ["<must-have skills>"],
    "preferred_skills": ["<nice-to-have skills>"],
    "required_experience_years": {{"min": <int>, "max": <int or null>}},
    "education_requirements": ["<required degrees/certifications>"],
    "key_responsibilities": ["<main responsibilities>"],
    "domain": "<industry/domain>",
    "tech_stack": {{
        "languages": ["<required programming languages>"],
        "frameworks": ["<required frameworks>"],
        "databases": ["<required databases>"],
        "cloud": ["<required cloud services>"],
        "tools": ["<required tools>"],
        "other": ["<other technologies>"]
    }},
    "emphasis_areas": ["<areas the JD emphasizes most strongly>"],
    "culture_signals": ["<any culture/values mentioned>"],
    "red_flags_to_watch": ["<what should disqualify a candidate>"]
}}
```

JOB DESCRIPTION:
{jd_text}
"""


class JDParser:
    """Parses job descriptions into structured requirements."""

    def __init__(self):
        settings = get_settings()
        self.llm = ChatGoogleGenerativeAI(
            model=settings.llm_model,
            google_api_key=settings.google_api_key,
            temperature=0.1,
        )

    async def parse(self, jd_text: str) -> dict:
        """Parse a JD into structured requirements."""
        logger.info("parsing_jd", length=len(jd_text))

        try:
            prompt = JD_PARSE_PROMPT.format(jd_text=jd_text[:5000])
            messages = [
                SystemMessage(content="You are an expert job description analyst. Return ONLY valid JSON."),
                HumanMessage(content=prompt),
            ]

            response = await self.llm.ainvoke(messages)
            result = self._parse_response(response.content)

            logger.info(
                "jd_parsed",
                title=result.get("title", ""),
                required_skills=len(result.get("required_skills", [])),
            )
            return result

        except Exception as e:
            logger.error("jd_parsing_failed", error=str(e))
            return {
                "title": "Unknown",
                "required_skills": [],
                "preferred_skills": [],
                "tech_stack": {},
                "emphasis_areas": [],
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
