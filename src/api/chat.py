"""
Chat API Routes
RAG-powered conversational Q&A.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import get_db
from src.schemas.chat import ChatRequest, ChatResponse
from src.services.chat_service import ChatService
from src.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.post("/chat", response_model=ChatResponse, summary="Chat with candidate pool")
async def chat_query(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Ask natural language questions across the candidate pool.

    Examples:
    - "Which candidate has the deepest RAG experience?"
    - "Compare candidate 2 and candidate 7 on agentic AI"
    - "Who among the top 5 has production Docker experience?"
    """
    service = ChatService(db)
    result = await service.query(
        question=request.query,
        job_id=request.job_id,
        top_k=request.top_k,
    )

    return ChatResponse(
        answer=result.get("answer", ""),
        citations=[
            {
                "candidate_name": c.get("candidate_name", ""),
                "candidate_id": c.get("candidate_id", ""),
                "section": c.get("section", ""),
                "page_number": c.get("page_number", 1),
                "relevant_text": c.get("relevant_text", ""),
                "relevance_score": c.get("relevance_score", 0.0),
            }
            for c in result.get("citations", [])
        ],
        query=request.query,
    )
