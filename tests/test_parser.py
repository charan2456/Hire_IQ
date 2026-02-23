"""
Test Suite: PDF Parser
"""

import os
import tempfile
from pathlib import Path

import pytest

from src.tools.pdf_parser import ResumeParser


class TestResumeParser:
    """Tests for the ResumeParser tool."""

    def setup_method(self):
        self.parser = ResumeParser()

    def test_section_identification(self):
        """Test that section patterns correctly identify resume sections."""
        text = """
John Doe
john@example.com

Education
B.Tech Computer Science, IIT Delhi, 2020
GPA: 8.5

Experience
Software Engineer at Google — Jan 2021 - Present
- Built distributed systems serving 10M users
- Led migration to microservices architecture

Senior Developer at Startup — Jun 2019 - Dec 2020
- Developed FastAPI backend with async processing

Projects
AI-powered resume screening platform
- Technologies: Python, FastAPI, LangChain, ChromaDB

Skills
Python, FastAPI, Docker, Kubernetes, PostgreSQL, Redis

Certifications
AWS Solutions Architect — 2022
"""
        sections = self.parser._identify_sections(text)

        assert "education" in sections
        assert "experience" in sections
        assert "projects" in sections
        assert "skills" in sections
        assert "certifications" in sections

    def test_chunk_for_embedding(self):
        """Test chunking produces valid chunks with metadata."""
        parsed = {
            "sections": {
                "experience": "Senior Engineer at TechCo. Built production ML pipelines processing 1M records daily. " * 50,
                "skills": "Python FastAPI Docker Kubernetes",
            },
            "full_text": "Full resume text here " * 100,
        }

        chunks = self.parser.chunk_for_embedding(
            parsed, candidate_id="test-123", candidate_name="John Doe"
        )

        assert len(chunks) > 0
        for chunk in chunks:
            assert "text" in chunk
            assert "metadata" in chunk
            assert chunk["metadata"]["candidate_id"] == "test-123"
            assert chunk["metadata"]["candidate_name"] == "John Doe"
            assert "section" in chunk["metadata"]

    def test_chunk_fallback_to_full_text(self):
        """Test that chunking falls back to full_text when no sections found."""
        parsed = {
            "sections": {},
            "full_text": "This is a resume with no clear sections. " * 50,
        }

        chunks = self.parser.chunk_for_embedding(
            parsed, candidate_id="test-456", candidate_name="Jane Doe"
        )

        assert len(chunks) > 0
        assert chunks[0]["metadata"]["section"] == "full_text"

    def test_unsupported_file_type(self):
        """Test that unsupported file types raise ValueError."""
        with pytest.raises(ValueError, match="Unsupported file type"):
            self.parser.parse("/tmp/resume.txt")

    def test_empty_sections(self):
        """Test section identification with empty text."""
        sections = self.parser._identify_sections("")
        assert isinstance(sections, dict)
        assert len(sections) == 0
