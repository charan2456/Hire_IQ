"""
Chat Agent (RAG)
Conversational Q&A across the entire candidate pool with citations.
"""

import json

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from src.config import get_settings
from src.tools.vector_store import VectorStore
from src.utils.logging import get_logger

logger = get_logger(__name__)

RAG_SYSTEM_PROMPT = """You are a Talent Intelligence Analyst for HireIQ. You have access to parsed resumes and scores for all candidates in a hiring pipeline.

When answering questions:
1. ALWAYS cite your sources: "Candidate Name — Section, Page X"
2. When comparing candidates, structure your answer clearly with a comparison table if useful
3. Be specific — mention exact technologies, years, project details
4. If you don't have enough information, say so clearly
5. For ranking/comparison questions, reference actual scores and evidence

You will receive relevant resume chunks retrieved from the database. Use ONLY the provided context to answer — do not fabricate information.
"""

RAG_QUERY_PROMPT = """Based on the following retrieved resume excerpts, answer the user's question.

RETRIEVED CONTEXT:
{context}

CANDIDATE SCORES (if available):
{scores_context}

USER QUESTION: {query}

Provide a thorough answer with specific citations in format: (Candidate Name — Section, Page X).
If comparing candidates, use a structured comparison.
"""


class ChatAgent:
    """
    RAG-powered conversational Q&A across all candidates.
    Retrieves relevant chunks from ChromaDB and answers with citations.
    """

    def __init__(self):
        settings = get_settings()
        self.vector_store = VectorStore()
        self.llm = ChatGoogleGenerativeAI(
            model=settings.llm_model,
            google_api_key=settings.google_api_key,
            temperature=0.3,
        )

    async def query(
        self,
        question: str,
        job_id: str | None = None,
        scores_data: list[dict] | None = None,
        top_k: int = 10,
    ) -> dict:
        """
        Answer a question about the candidate pool using RAG.

        Args:
            question: Natural language question from recruiter
            job_id: Optional job ID to scope the search
            scores_data: Optional candidate scores for context
            top_k: Number of chunks to retrieve

        Returns:
            Answer with citations
        """
        logger.info("chat_agent_query", question=question[:100], job_id=job_id)

        # Step 1: Retrieve relevant chunks from ChromaDB
        search_results = self.vector_store.search(
            query=question,
            n_results=top_k,
        )

        if not search_results:
            return {
                "answer": "I don't have enough information to answer that question. "
                "Please check that resumes have been uploaded and processed.",
                "citations": [],
                "query": question,
            }

        # Step 2: Build context from retrieved chunks
        context = self._build_context(search_results)

        # Step 3: Build scores context if available
        scores_context = self._build_scores_context(scores_data) if scores_data else "No scores available."

        # Step 4: Generate answer with LLM
        try:
            prompt = RAG_QUERY_PROMPT.format(
                context=context,
                scores_context=scores_context,
                query=question,
            )

            messages = [
                SystemMessage(content=RAG_SYSTEM_PROMPT),
                HumanMessage(content=prompt),
            ]

            response = await self.llm.ainvoke(messages)

            # Build citations from search results
            citations = [
                {
                    "candidate_name": r["candidate_name"],
                    "candidate_id": r["candidate_id"],
                    "section": r["section"],
                    "page_number": r["page_number"],
                    "relevant_text": r["text"][:200],
                    "relevance_score": r["relevance_score"],
                }
                for r in search_results
            ]

            result = {
                "answer": response.content,
                "citations": citations,
                "query": question,
            }

            logger.info(
                "chat_agent_complete",
                query=question[:100],
                num_citations=len(citations),
            )

            return result

        except Exception as e:
            logger.error("chat_agent_failed", error=str(e))
            return {
                "answer": f"An error occurred while processing your question: {str(e)}",
                "citations": [],
                "query": question,
            }

    def _build_context(self, search_results: list[dict]) -> str:
        """Build context string from search results."""
        context_parts = []
        for i, r in enumerate(search_results, 1):
            context_parts.append(
                f"[{i}] Candidate: {r['candidate_name']} | "
                f"Section: {r['section']} | Page: {r['page_number']}\n"
                f"{r['text']}\n"
            )
        return "\n---\n".join(context_parts)

    def _build_scores_context(self, scores_data: list[dict]) -> str:
        """Build scores summary for context."""
        parts = []
        for s in scores_data[:10]:  # Limit to top 10
            parts.append(
                f"- {s.get('name', 'Unknown')}: HireIQ Score {s.get('hireiq_score', 'N/A')}/10 "
                f"(Rank #{s.get('rank', 'N/A')})"
            )
        return "\n".join(parts) if parts else "No scores available."
