"""
Test Suite: Vector Store
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch

from src.tools.vector_store import VectorStore


class TestVectorStore:
    """Tests for ChromaDB vector store operations."""

    @pytest.fixture(autouse=True)
    def setup_teardown(self):
        """Create a temporary ChromaDB directory for tests."""
        self.temp_dir = tempfile.mkdtemp()
        with patch("src.tools.vector_store.get_settings") as mock_settings:
            mock_settings.return_value.chroma_persist_dir = self.temp_dir
            mock_settings.return_value.chroma_collection_name = "test_collection"
            mock_settings.return_value.embedding_model = "all-MiniLM-L6-v2"
            self.store = VectorStore()
        yield
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_ingest_and_search(self):
        """Test ingesting chunks and searching."""
        chunks = [
            {
                "text": "Expert in building production FastAPI services with async processing",
                "metadata": {
                    "candidate_id": "cand-1",
                    "candidate_name": "Alice",
                    "section": "experience",
                    "chunk_index": 0,
                    "page_number": 1,
                },
            },
            {
                "text": "Built RAG systems using ChromaDB and LangChain for document Q&A",
                "metadata": {
                    "candidate_id": "cand-2",
                    "candidate_name": "Bob",
                    "section": "projects",
                    "chunk_index": 0,
                    "page_number": 1,
                },
            },
        ]

        count = self.store.ingest_resume_chunks(chunks)
        assert count == 2

        # Search for RAG-related experience
        results = self.store.search("RAG experience with vector databases", n_results=2)
        assert len(results) > 0
        # Bob should be most relevant
        assert any(r["candidate_name"] == "Bob" for r in results)

    def test_ingest_empty(self):
        """Test ingesting empty list."""
        count = self.store.ingest_resume_chunks([])
        assert count == 0

    def test_collection_stats(self):
        """Test getting collection statistics."""
        stats = self.store.get_collection_stats()
        assert "total_chunks" in stats
        assert "collection_name" in stats
        assert stats["collection_name"] == "test_collection"

    def test_delete_candidate(self):
        """Test deleting a candidate's vectors."""
        chunks = [
            {
                "text": "Test chunk for deletion",
                "metadata": {
                    "candidate_id": "delete-me",
                    "candidate_name": "Delete Test",
                    "section": "test",
                    "chunk_index": 0,
                    "page_number": 1,
                },
            },
        ]
        self.store.ingest_resume_chunks(chunks)
        assert self.store.get_collection_stats()["total_chunks"] >= 1

        self.store.delete_candidate("delete-me")
        # After deletion, searching for this candidate should return no results
        results = self.store.search("Test chunk", n_results=5, candidate_id="delete-me")
        assert len(results) == 0
