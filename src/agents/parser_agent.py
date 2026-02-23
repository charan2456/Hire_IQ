"""
Parser Agent
Ingests PDF/DOCX resumes, extracts structured JSON, and runs adversarial detection.
"""

import json

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from src.config import get_settings
from src.tools.pdf_parser import ResumeParser
from src.tools.adversarial_detector import AdversarialDetector
from src.utils.logging import get_logger

logger = get_logger(__name__)

STRUCTURE_EXTRACTION_PROMPT = """You are a senior resume analyst. Given the raw text extracted from a resume, produce a structured JSON representation.

Extract ALL of the following fields. If a field is not found, use null or an empty list.

Return ONLY valid JSON:
```json
{{
    "personal_info": {{
        "name": "<full name>",
        "email": "<email or null>",
        "phone": "<phone or null>",
        "location": "<city, state/country or null>",
        "linkedin": "<LinkedIn URL or null>",
        "github": "<GitHub URL or null>",
        "portfolio": "<portfolio URL or null>"
    }},
    "education": [
        {{
            "institution": "<university/college name>",
            "degree": "<degree type (B.Tech, M.S., etc.)>",
            "field": "<field of study>",
            "year": "<graduation year or expected>",
            "gpa": "<GPA if mentioned or null>",
            "tier": "<top_tier|mid_tier|other based on institution reputation>"
        }}
    ],
    "experience": [
        {{
            "company": "<company name>",
            "role": "<job title>",
            "start_date": "<start date>",
            "end_date": "<end date or 'Present'>",
            "duration_months": <estimated months as integer>,
            "responsibilities": ["<key responsibilities>"],
            "technologies": ["<technologies used in this role>"],
            "is_production": <boolean - did they work on production systems?>,
            "scale_indicators": ["<any mentions of scale: users, data size, requests/sec>"]
        }}
    ],
    "projects": [
        {{
            "name": "<project name>",
            "description": "<what the project does>",
            "technologies": ["<tech used>"],
            "outcomes": ["<measurable outcomes or results>"],
            "links": ["<GitHub/demo URLs>"],
            "complexity_signals": ["<indicators of project complexity>"]
        }}
    ],
    "skills": {{
        "listed": ["<skills explicitly listed in skills section>"],
        "inferred_from_experience": ["<skills inferred from experience/projects>"]
    }},
    "certifications": [
        {{
            "name": "<certification name>",
            "issuer": "<issuing organization>",
            "year": "<year or null>"
        }}
    ],
    "total_experience_years": <estimated total years of experience as float>,
    "career_summary": "<1-2 sentence career summary>"
}}
```

RESUME TEXT:
{resume_text}
"""


class ParserAgent:
    """
    Parses resumes into structured JSON and detects adversarial manipulation.
    """

    def __init__(self):
        settings = get_settings()
        self.resume_parser = ResumeParser()
        self.adversarial_detector = AdversarialDetector()
        self.llm = ChatGoogleGenerativeAI(
            model=settings.llm_model,
            google_api_key=settings.google_api_key,
            temperature=0.1,
        )

    async def process(self, file_path: str) -> dict:
        """
        Full parsing pipeline: extract text → structure it → detect adversarial content.

        Args:
            file_path: Local path to the resume file

        Returns:
            Complete parsed resume with structured data and adversarial flags
        """
        logger.info("parser_agent_start", file_path=file_path)

        # Step 1: Extract raw text and sections
        raw_parsed = self.resume_parser.parse(file_path)

        # Step 2: LLM-powered structured extraction
        structured_data = await self._extract_structure(raw_parsed["full_text"])

        # Step 3: Adversarial detection
        adversarial_flags = await self.adversarial_detector.detect(raw_parsed)

        # Merge validated/unvalidated skills from adversarial detector
        if "skills" in structured_data:
            structured_data["skills"]["validated"] = adversarial_flags.get("validated_skills", [])
            structured_data["skills"]["unvalidated"] = adversarial_flags.get("unvalidated_skills", [])

        result = {
            "parsed_data": structured_data,
            "adversarial_flags": adversarial_flags,
            "raw_sections": raw_parsed["sections"],
            "metadata": raw_parsed["metadata"],
            "full_text": raw_parsed["full_text"],
        }

        logger.info(
            "parser_agent_complete",
            name=structured_data.get("personal_info", {}).get("name", "unknown"),
            experience_count=len(structured_data.get("experience", [])),
            projects_count=len(structured_data.get("projects", [])),
            authenticity=adversarial_flags.get("overall_authenticity", 0),
        )

        return result

    async def _extract_structure(self, resume_text: str) -> dict:
        """Use LLM to extract structured data from raw resume text."""
        try:
            prompt = STRUCTURE_EXTRACTION_PROMPT.format(
                resume_text=resume_text[:8000]
            )

            messages = [
                SystemMessage(
                    content="You are an expert resume parser. Extract ALL information "
                    "accurately. Do not fabricate data — if something isn't in the "
                    "resume, use null. Return ONLY valid JSON."
                ),
                HumanMessage(content=prompt),
            ]

            response = await self.llm.ainvoke(messages)
            return self._parse_json_response(response.content)

        except Exception as e:
            logger.error("structure_extraction_failed", error=str(e))
            return {
                "personal_info": {"name": "Unknown"},
                "education": [],
                "experience": [],
                "projects": [],
                "skills": {"listed": [], "inferred_from_experience": []},
                "certifications": [],
                "error": str(e),
            }

    def _parse_json_response(self, response_text: str) -> dict:
        """Parse LLM JSON response, handling code blocks."""
        text = response_text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        if text.startswith("json"):
            text = text[4:].strip()
        return json.loads(text)
