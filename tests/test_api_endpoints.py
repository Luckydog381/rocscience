"""
Tests for API endpoints
"""
import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient
from unittest.mock import patch, MagicMock

from app import app
from core.session_manager import ConversationSession, ChatMessage, MessageRole


class TestAgentEndpoints:
    """Test the AI Agent API endpoints"""
    
    @pytest.fixture
    def client(self):
        """FastAPI test client"""
        return TestClient(app)
    
    @pytest.mark.asyncio
    async def test_create_session(self, async_client: AsyncClient):
        """Test session creation endpoint"""
        response = await async_client.post(
            "/api/agent/sessions",
            json={"user_id": "test_user"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "session_id" in data["data"]
        assert data["data"]["user_id"] == "test_user"
    
    @pytest.mark.asyncio
    async def test_chat_endpoint(self, async_client: AsyncClient):
        """Test chat endpoint"""
        # First create a session
        session_response = await async_client.post(
            "/api/agent/sessions",
            json={"user_id": "test_user"}
        )
        session_id = session_response.json()["data"]["session_id"]
        
        # Send a message
        response = await async_client.post(
            "/api/agent/chat",
            json={
                "session_id": session_id,
                "message": "Hello, can you help with geotechnical calculations?",
                "include_rag": True
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "response" in data["data"]
        assert "session_id" in data["data"]
        assert data["data"]["session_id"] == session_id
    
    @pytest.mark.asyncio
    async def test_get_session_history(self, async_client: AsyncClient):
        """Test getting session history"""
        # Create session and send message first
        session_response = await async_client.post(
            "/api/agent/sessions",
            json={"user_id": "test_user"}
        )
        session_id = session_response.json()["data"]["session_id"]
        
        await async_client.post(
            "/api/agent/chat",
            json={
                "session_id": session_id,
                "message": "Test message",
                "include_rag": False
            }
        )
        
        # Get history
        response = await async_client.get(f"/api/agent/sessions/{session_id}/history")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "messages" in data["data"]
        assert len(data["data"]["messages"]) > 0
    
    @pytest.mark.asyncio
    async def test_get_session_info(self, async_client: AsyncClient):
        """Test getting session information"""
        # Create session first
        session_response = await async_client.post(
            "/api/agent/sessions",
            json={"user_id": "test_user"}
        )
        session_id = session_response.json()["data"]["session_id"]
        
        # Get session info
        response = await async_client.get(f"/api/agent/sessions/{session_id}/info")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["data"]["session_id"] == session_id
        assert data["data"]["message_count"] >= 0
        assert "created_at" in data["data"]
    
    @pytest.mark.asyncio
    async def test_list_tools(self, async_client: AsyncClient):
        """Test listing available tools"""
        response = await async_client.get("/api/agent/tools")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert isinstance(data["data"], list)
        assert len(data["data"]) > 0
        
        # Check tool structure
        tool = data["data"][0]
        assert "name" in tool
        assert "description" in tool
        assert "parameters" in tool
    
    @pytest.mark.asyncio
    async def test_delete_session(self, async_client: AsyncClient):
        """Test session deletion"""
        # Create session first
        session_response = await async_client.post(
            "/api/agent/sessions",
            json={"user_id": "test_user"}
        )
        session_id = session_response.json()["data"]["session_id"]
        
        # Delete session
        response = await async_client.delete(f"/api/agent/sessions/{session_id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
    
    @pytest.mark.asyncio
    async def test_health_check(self, async_client: AsyncClient):
        """Test agent health check"""
        response = await async_client.get("/api/agent/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "agent" in data["data"]
        assert "tools_available" in data["data"]
    
    @pytest.mark.asyncio
    async def test_nonexistent_session(self, async_client: AsyncClient):
        """Test handling of non-existent session"""
        response = await async_client.post(
            "/api/agent/chat",
            json={
                "session_id": "nonexistent-session-id",
                "message": "Test message"
            }
        )
        
        assert response.status_code == 404
    
    @pytest.mark.asyncio
    async def test_invalid_request(self, async_client: AsyncClient):
        """Test handling of invalid request"""
        response = await async_client.post(
            "/api/agent/chat",
            json={"message": "Missing session_id"}
        )
        
        assert response.status_code == 422  # Validation error


class TestCalculationEndpoints:
    """Test calculation API endpoints"""
    
    @pytest.mark.asyncio
    async def test_settlement_calculation(self, async_client: AsyncClient):
        """Test settlement calculation endpoint"""
        response = await async_client.post(
            "/api/calculations/settlement",
            json={
                "load_kn": 500.0,
                "youngs_modulus_kpa": 30000.0,
                "description": "Test settlement calculation"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
        assert "immediate_settlement_mm" in data["results"]
        assert data["method"] == "Simplified Elastic Method"
    
    @pytest.mark.asyncio
    async def test_bearing_capacity_calculation(self, async_client: AsyncClient):
        """Test bearing capacity calculation endpoint"""
        response = await async_client.post(
            "/api/calculations/bearing_capacity",
            json={
                "footing_diameter_m": 2.0,
                "unit_weight_kn_m3": 18.0,
                "footing_depth_m": 1.5,
                "friction_angle_deg": 30.0,
                "description": "Test bearing capacity calculation"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
        assert "ultimate_bearing_capacity_kPa" in data["results"]
        assert data["method"] == "Terzaghi (1943)"


class TestRAGEndpoints:
    """Test RAG API endpoints"""
    
    @pytest.mark.asyncio
    async def test_query_knowledge_base(self, async_client: AsyncClient):
        """Test querying the knowledge base"""
        response = await async_client.post(
            "/api/rag/query",
            json={
                "question": "What is settlement analysis?",
                "top_k": 5
            }
        )
        
        # May return 200 or error depending on vector store setup
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = response.json()
            assert "answer" in data
            assert "sources" in data
    
    @pytest.mark.asyncio
    async def test_rag_health_check(self, async_client: AsyncClient):
        """Test RAG health check"""
        response = await async_client.get("/api/rag/health")
        
        # Should always return a response (healthy or unhealthy)
        assert response.status_code == 200
        data = response.json()
        assert "status" in data


class TestCrawlerEndpoints:
    """Test web crawler API endpoints"""
    
    @pytest.mark.asyncio
    async def test_get_crawl_presets(self, async_client: AsyncClient):
        """Test getting crawl presets"""
        response = await async_client.get("/api/crawler/crawl/presets")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)
        assert len(data) > 0
        
        # Check preset structure
        preset_key = list(data.keys())[0]
        preset = data[preset_key]
        assert "name" in preset
        assert "urls" in preset
        assert "description" in preset
    
    @pytest.mark.asyncio
    async def test_start_crawl_invalid_preset(self, async_client: AsyncClient):
        """Test starting crawl with invalid preset"""
        response = await async_client.post(
            "/api/crawler/crawl/start",
            json={
                "preset": "invalid_preset",
                "max_depth": 2
            }
        )
        
        assert response.status_code == 400


class TestMainAppEndpoints:
    """Test main application endpoints"""
    
    @pytest.mark.asyncio
    async def test_main_health_check(self, async_client: AsyncClient):
        """Test main application health check"""
        response = await async_client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "data" in data
        assert data["data"]["status"] == "healthy"
        assert "services" in data["data"]
        assert "uptime_seconds" in data["data"]
    
    @pytest.mark.asyncio
    async def test_cors_headers(self, async_client: AsyncClient):
        """Test CORS headers are present"""
        response = await async_client.options("/api/agent/sessions")
        
        # CORS headers should be present
        assert "access-control-allow-origin" in response.headers
