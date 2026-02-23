"""HireIQ Test Configuration."""

import pytest
import os

# Set test environment variables
os.environ.setdefault("GOOGLE_API_KEY", "test-api-key")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///test.db")
os.environ.setdefault("LOG_LEVEL", "WARNING")
