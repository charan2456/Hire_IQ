"""
Adversarial Resume Detector
Two-pronged detection:
1. AI-Generation Detection: Perplexity + stylistic analysis
2. Keyword Stuffing: Skill-to-project cross-validation
"""

import json
from typing import Optional

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from src.config import get_settings
from src.utils.logging import get_logger

logger = get_logger(__name__)

ADVERSARIAL_DETECTION_PROMPT = """You are an expert resume fraud analyst. Your job is to detect two types of resume manipulation:

1. **AI-Generated Content Detection**:
   - Analyze the writing style for signs of AI generation
   - Look for: unnaturally consistent sentence structure, overly polished language,
     generic buzzwords without specifics, lack of personal voice/quirks
   - GENUINE resumes have: inconsistent formatting, varied sentence lengths,
     specific details (dates, numbers, team sizes), personal touches

2. **Keyword Stuffing Detection**:
   - Cross-validate EACH claimed skill against project/experience descriptions
   - For each skill listed, check: Is there a project or role that demonstrates actual USE?
   - Example: If someone claims "RAG systems" → check if any project mentions
     vector databases, embeddings, retrieval pipelines, ChromaDB/Pinecone/FAISS
   - Example: If someone claims "Kubernetes" → check for deployment, pods, clusters mentions

Analyze the following resume text and return a JSON response:

```json
{
    "ai_generation_analysis": {
        "score": <float 0-1, 0=definitely human, 1=definitely AI>,
        "confidence": <float 0-1>,
        "evidence": ["<specific observations>"],
        "writing_style_notes": "<analysis of writing patterns>"
    },
    "keyword_stuffing_analysis": {
        "validated_skills": ["<skills with project evidence>"],
        "unvalidated_skills": ["<skills with NO project evidence>"],
        "flagged_inconsistencies": [
            {
                "claimed_skill": "<skill>",
                "issue": "<why it's suspicious>",
                "confidence": <float 0-1>
            }
        ]
    },
    "overall_authenticity": <float 0-1, 1=fully authentic>,
    "risk_level": "<low|medium|high>",
    "summary": "<1-2 sentence assessment>"
}
```

RESUME TEXT:
{resume_text}

LISTED SKILLS:
{skills_list}

PROJECT/EXPERIENCE DESCRIPTIONS:
{projects_text}
"""


class AdversarialDetector:
    """Detects AI-generated content and keyword stuffing in resumes."""

    def __init__(self):
        settings = get_settings()
        self.llm = ChatGoogleGenerativeAI(
            model=settings.llm_model,
            google_api_key=settings.google_api_key,
            temperature=0.1,  # Low temp for analytical tasks
        )

    async def detect(self, parsed_resume: dict) -> dict:
        """
        Run adversarial detection on a parsed resume.

        Args:
            parsed_resume: Output from ResumeParser.parse()

        Returns:
            Adversarial detection results with scores and flags.
        """
        logger.info("running_adversarial_detection")

        full_text = parsed_resume.get("full_text", "")
        sections = parsed_resume.get("sections", {})

        # Extract skills and projects for cross-validation
        skills_text = sections.get("skills", "No skills section found")
        projects_text = "\n\n".join(
            [
                sections.get("experience", ""),
                sections.get("projects", ""),
            ]
        ).strip() or "No experience/projects section found"

        try:
            prompt = ADVERSARIAL_DETECTION_PROMPT.format(
                resume_text=full_text[:5000],  # Limit to avoid token overflow
                skills_list=skills_text[:1500],
                projects_text=projects_text[:3000],
            )

            messages = [
                SystemMessage(content="You are an expert resume fraud analyst. Return ONLY valid JSON."),
                HumanMessage(content=prompt),
            ]

            response = await self.llm.ainvoke(messages)
            result = self._parse_response(response.content)

            logger.info(
                "adversarial_detection_complete",
                authenticity=result.get("overall_authenticity", 0),
                risk_level=result.get("risk_level", "unknown"),
                flagged_skills=len(result.get("keyword_stuffing_analysis", {}).get("flagged_inconsistencies", [])),
            )

            return self._normalize_result(result)

        except Exception as e:
            logger.error("adversarial_detection_failed", error=str(e))
            return self._default_result(str(e))

    def _parse_response(self, response_text: str) -> dict:
        """Parse LLM response, handling markdown code blocks."""
        text = response_text.strip()
        # Remove markdown code block if present
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        if text.startswith("json"):
            text = text[4:].strip()
        return json.loads(text)

    def _normalize_result(self, raw: dict) -> dict:
        """Normalize LLM output into a consistent schema."""
        ai_analysis = raw.get("ai_generation_analysis", {})
        stuffing_analysis = raw.get("keyword_stuffing_analysis", {})

        return {
            "ai_generation_score": float(ai_analysis.get("score", 0.0)),
            "ai_generation_confidence": float(ai_analysis.get("confidence", 0.0)),
            "ai_evidence": ai_analysis.get("evidence", []),
            "writing_style_notes": ai_analysis.get("writing_style_notes", ""),
            "validated_skills": stuffing_analysis.get("validated_skills", []),
            "unvalidated_skills": stuffing_analysis.get("unvalidated_skills", []),
            "keyword_stuffing_flags": stuffing_analysis.get("flagged_inconsistencies", []),
            "flagged_skills": [
                f["claimed_skill"]
                for f in stuffing_analysis.get("flagged_inconsistencies", [])
            ],
            "overall_authenticity": float(raw.get("overall_authenticity", 1.0)),
            "risk_level": raw.get("risk_level", "low"),
            "confidence": float(ai_analysis.get("confidence", 0.0)),
            "summary": raw.get("summary", ""),
        }

    def _default_result(self, error_msg: str) -> dict:
        """Return safe defaults if detection fails."""
        return {
            "ai_generation_score": 0.0,
            "ai_generation_confidence": 0.0,
            "ai_evidence": [],
            "writing_style_notes": f"Detection failed: {error_msg}",
            "validated_skills": [],
            "unvalidated_skills": [],
            "keyword_stuffing_flags": [],
            "flagged_skills": [],
            "overall_authenticity": 1.0,
            "risk_level": "unknown",
            "confidence": 0.0,
            "summary": f"Adversarial detection could not be completed: {error_msg}",
        }
