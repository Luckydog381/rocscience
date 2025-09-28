"""
Test configuration and fixtures for the Rocscience AI Agent API
"""
import pytest
import asyncio
from typing import Generator
from fastapi.testclient import TestClient
from httpx import AsyncClient

from app import app
from core.session_manager import get_session_manager
from core.tool_registry import get_tool_registry
from ai_agent_enhanced import EnhancedAIAgent


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def client() -> TestClient:
    """Test client for FastAPI app"""
    return TestClient(app)


@pytest.fixture
async def async_client() -> AsyncClient:
    """Async test client for FastAPI app"""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def session_manager():
    """Session manager instance for testing"""
    return get_session_manager()


@pytest.fixture
def tool_registry():
    """Tool registry instance for testing"""
    return get_tool_registry()


@pytest.fixture
def ai_agent():
    """AI Agent instance for testing"""
    return EnhancedAIAgent()


@pytest.fixture
def sample_chat_message():
    """Sample chat message for testing"""
    return {
        "message": "Calculate settlement for a load of 500 kN and Young's modulus of 30000 kPa",
        "include_rag": True,
        "max_tool_calls": 3
    }


@pytest.fixture
def sample_bearing_capacity_message():
    """Sample bearing capacity message for testing"""
    return {
        "message": "Calculate bearing capacity for a 2m diameter footing",
        "include_rag": True,
        "max_tool_calls": 3
    }
