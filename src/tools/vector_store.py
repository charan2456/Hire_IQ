"""
ChromaDB Vector Store Operations
Manages resume embeddings for RAG-powered candidate Q&A.
"""

from typing import Optional
import uuid

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

from src.config import get_settings
from src.utils.logging import get_logger

logger = get_logger(__name__)


class VectorStore:
    """ChromaDB vector store for resume chunks with metadata."""

    def __init__(self):
        settings = get_settings()
        self.client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
        self.embedding_fn = SentenceTransformerEmbeddingFunction(
            model_name=settings.embedding_model
        )
        self.collection = self.client.get_or_create_collection(
            name=settings.chroma_collection_name,
            embedding_function=self.embedding_fn,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(
            "vector_store_initialized",
            collection=settings.chroma_collection_name,
            count=self.collection.count(),
        )

    def ingest_resume_chunks(self, chunks: list[dict]) -> int:
        """
        Ingest resume chunks into ChromaDB.

        Args:
            chunks: List of {"text": str, "metadata": dict} from ResumeParser.chunk_for_embedding()

        Returns:
            Number of chunks ingested
        """
        if not chunks:
            return 0

        ids = [f"{chunk['metadata']['candidate_id']}_{i}" for i, chunk in enumerate(chunks)]
        documents = [chunk["text"] for chunk in chunks]
        metadatas = [chunk["metadata"] for chunk in chunks]

        self.collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
        )

        logger.info(
            "chunks_ingested",
            candidate_id=chunks[0]["metadata"]["candidate_id"],
            count=len(chunks),
        )
        return len(chunks)

    def search(
        self,
        query: str,
        n_results: int = 10,
        job_id: Optional[str] = None,
        candidate_id: Optional[str] = None,
    ) -> list[dict]:
        """
        Search for relevant resume chunks.

        Args:
            query: Search query text
            n_results: Number of results to return
            job_id: Optional filter by job ID
            candidate_id: Optional filter by candidate ID

        Returns:
            List of search results with metadata and relevance scores
        """
        where_filter = None
        if candidate_id:
            where_filter = {"candidate_id": candidate_id}

        results = self.collection.query(
            query_texts=[query],
            n_results=n_results,
            where=where_filter,
        )

        # Format results with citations
        formatted = []
        if results and results["documents"]:
            for i, doc in enumerate(results["documents"][0]):
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                distance = results["distances"][0][i] if results["distances"] else 0.0

                formatted.append(
                    {
                        "text": doc,
                        "candidate_id": metadata.get("candidate_id", ""),
                        "candidate_name": metadata.get("candidate_name", ""),
                        "section": metadata.get("section", ""),
                        "page_number": metadata.get("page_number", 1),
                        "relevance_score": round(1 - distance, 4),  # Convert distance to similarity
                    }
                )

        logger.info("vector_search", query=query[:100], results=len(formatted))
        return formatted

    def delete_candidate(self, candidate_id: str) -> None:
        """Delete all chunks for a candidate."""
        try:
            self.collection.delete(where={"candidate_id": candidate_id})
            logger.info("candidate_vectors_deleted", candidate_id=candidate_id)
        except Exception as e:
            logger.warning("vector_delete_failed", candidate_id=candidate_id, error=str(e))

    def delete_job(self, job_id: str) -> None:
        """Delete all chunks for all candidates in a job."""
        try:
            self.collection.delete(where={"job_id": job_id})
            logger.info("job_vectors_deleted", job_id=job_id)
        except Exception as e:
            logger.warning("vector_delete_failed", job_id=job_id, error=str(e))

    def get_collection_stats(self) -> dict:
        """Get collection statistics."""
        return {
            "total_chunks": self.collection.count(),
            "collection_name": self.collection.name,
        }
