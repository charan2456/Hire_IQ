"""
Chat Service
Business logic for RAG-powered candidate Q&A.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.chat_agent import ChatAgent
from src.models.candidate import Candidate
from src.utils.logging import get_logger

logger = get_logger(__name__)


class ChatService:
    """Handles RAG chat queries across the candidate pool."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.chat_agent = ChatAgent()

    async def query(self, question: str, job_id: str, top_k: int = 10) -> dict:
        """
        Answer a question about the candidate pool.

        Args:
            question: Natural language question
            job_id: Job ID to scope the search
            top_k: Number of chunks to retrieve

        Returns:
            Answer with citations
        """
        # Get candidate scores for context
        result = await self.db.execute(
            select(Candidate)
            .where(Candidate.job_id == job_id)
            .where(Candidate.overall_score.isnot(None))
            .order_by(Candidate.rank)
        )
        candidates = result.scalars().all()

        scores_data = [
            {
                "name": c.name,
                "hireiq_score": c.overall_score,
                "rank": c.rank,
            }
            for c in candidates
        ]

        return await self.chat_agent.query(
            question=question,
            job_id=job_id,
            scores_data=scores_data,
            top_k=top_k,
        )
