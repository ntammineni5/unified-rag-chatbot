"""Pytest configuration and fixtures."""

import os
import pytest
from typing import AsyncGenerator

# Set test environment variables
os.environ["OPENAI_API_KEY"] = "test-key"
os.environ["VECTOR_DB_URL"] = "http://localhost:6333"
os.environ["AUTH_MODE"] = "none"


@pytest.fixture
async def test_namespace() -> str:
    """Provide a test namespace."""
    return "test_namespace"


@pytest.fixture
def sample_text() -> str:
    """Provide sample text for testing."""
    return """
    This is a sample document for testing purposes.
    It contains multiple paragraphs and sentences.
    The chunking algorithm should split this into appropriate chunks.
    """


@pytest.fixture
def sample_metadata() -> dict:
    """Provide sample metadata for testing."""
    return {
        "source_type": "pdf",
        "source_id": "test-doc-123",
        "title": "Test Document",
        "namespace": "test",
    }
