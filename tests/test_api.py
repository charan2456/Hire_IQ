"""
Test Suite: FastAPI API Endpoints
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient

from src.main import app


@pytest.fixture
def client():
    """FastAPI test client."""
    return TestClient(app)


class TestHealthEndpoint:
    """Tests for the health check endpoint."""

    def test_health_check(self, client):
        """Test health endpoint returns healthy."""
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "HireIQ"
        assert "version" in data

    def test_root_endpoint(self, client):
        """Test root endpoint returns API info."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "HireIQ"
        assert "endpoints" in data
        assert "upload" in data["endpoints"]
        assert "chat" in data["endpoints"]


class TestChatEndpoint:
    """Tests for the chat API schema validation."""

    def test_chat_requires_query(self, client):
        """Test chat endpoint requires query field."""
        response = client.post("/api/v1/chat", json={"job_id": "test"})
        assert response.status_code == 422  # Validation error

    def test_chat_requires_job_id(self, client):
        """Test chat endpoint requires job_id field."""
        response = client.post("/api/v1/chat", json={"query": "test?"})
        assert response.status_code == 422

    def test_chat_top_k_validation(self, client):
        """Test top_k must be between 1 and 50."""
        response = client.post("/api/v1/chat", json={
            "query": "test?",
            "job_id": "test",
            "top_k": 100,  # Too high
        })
        assert response.status_code == 422


class TestConfigSettings:
    """Tests for configuration settings."""

    def test_settings_defaults(self):
        """Test default settings values."""
        from src.config import Settings

        settings = Settings(
            google_api_key="test-key",
            database_url="postgresql+asyncpg://localhost/test",
        )
        assert settings.llm_model == "gemini-2.5-flash"
        assert settings.embedding_model == "all-MiniLM-L6-v2"
        assert settings.top_n_shortlist == 10
        assert settings.chroma_collection_name == "hireiq_resumes"
