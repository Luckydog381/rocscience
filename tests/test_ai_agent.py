"""
Tests for the AI Agent functionality
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from ai_agent_enhanced import EnhancedAIAgent
from core.session_manager import SessionManager, ConversationSession, ChatMessage, MessageRole
from core.tool_registry import ToolRegistry
from core.exceptions import SessionNotFoundError


class TestEnhancedAIAgent:
    """Test cases for the Enhanced AI Agent"""
    
    @pytest.fixture
    def mock_retriever(self):
        """Mock RAG retriever"""
        retriever = MagicMock()
        retriever.query = AsyncMock()
        retriever.query.return_value = MagicMock(
            answer="Sample RAG context about geotechnical engineering"
        )
        return retriever
    
    @pytest.fixture
    def mock_session_manager(self):
        """Mock session manager"""
        session_manager = MagicMock(spec=SessionManager)
        session = ConversationSession()
        session_manager.create_session.return_value = session
        session_manager.get_session.return_value = session
        session_manager.update_session.return_value = None
        return session_manager
    
    @pytest.fixture
    def mock_tool_registry(self):
        """Mock tool registry"""
        tool_registry = MagicMock(spec=ToolRegistry)
        tool_registry.call_tool = AsyncMock()
        tool_registry.call_tool.return_value = {
            "status": "success",
            "tool": "calculate_settlement",
            "result": {
                "results": {"immediate_settlement_mm": 25.0},
                "method": "Simplified Elastic Method"
            }
        }
        return tool_registry
    
    def test_agent_initialization(self, mock_session_manager, mock_tool_registry, mock_retriever):
        """Test agent initialization"""
        agent = EnhancedAIAgent(
            session_manager=mock_session_manager,
            tool_registry=mock_tool_registry,
            retriever=mock_retriever
        )
        
        assert agent.session_manager == mock_session_manager
        assert agent.tool_registry == mock_tool_registry
        assert agent.retriever == mock_retriever
    
    @pytest.mark.asyncio
    async def test_create_session(self, mock_session_manager, mock_tool_registry, mock_retriever):
        """Test session creation"""
        agent = EnhancedAIAgent(
            session_manager=mock_session_manager,
            tool_registry=mock_tool_registry,
            retriever=mock_retriever
        )
        
        session_id = await agent.create_session(user_id="test_user")
        
        mock_session_manager.create_session.assert_called_once_with(user_id="test_user")
        assert isinstance(session_id, str)
    
    @pytest.mark.asyncio
    async def test_process_settlement_message(self, mock_session_manager, mock_tool_registry, mock_retriever):
        """Test processing a settlement calculation message"""
        agent = EnhancedAIAgent(
            session_manager=mock_session_manager,
            tool_registry=mock_tool_registry,
            retriever=mock_retriever
        )
        
        session = ConversationSession()
        mock_session_manager.get_session.return_value = session
        
        result = await agent.process_message(
            session_id="test_session",
            message="Calculate settlement for 500 kN load",
            include_rag=True
        )
        
        assert result["session_id"] == "test_session"
        assert "response" in result
        assert "tool_calls" in result
        assert result["rag_context_used"] is True
        mock_retriever.query.assert_called_once()
        mock_session_manager.get_session.assert_called_once_with("test_session")
        mock_session_manager.update_session.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_process_message_without_rag(self, mock_session_manager, mock_tool_registry, mock_retriever):
        """Test processing message without RAG"""
        agent = EnhancedAIAgent(
            session_manager=mock_session_manager,
            tool_registry=mock_tool_registry,
            retriever=mock_retriever
        )
        
        session = ConversationSession()
        mock_session_manager.get_session.return_value = session
        
        result = await agent.process_message(
            session_id="test_session",
            message="Hello",
            include_rag=False
        )
        
        assert result["rag_context_used"] is False
        mock_retriever.query.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_process_message_session_not_found(self, mock_session_manager, mock_tool_registry, mock_retriever):
        """Test processing message with non-existent session"""
        agent = EnhancedAIAgent(
            session_manager=mock_session_manager,
            tool_registry=mock_tool_registry,
            retriever=mock_retriever
        )
        
        mock_session_manager.get_session.return_value = None
        
        with pytest.raises(SessionNotFoundError):
            await agent.process_message(
                session_id="nonexistent_session",
                message="Test message"
            )
    
    def test_get_session_history(self, mock_session_manager, mock_tool_registry, mock_retriever):
        """Test getting session history"""
        agent = EnhancedAIAgent(
            session_manager=mock_session_manager,
            tool_registry=mock_tool_registry,
            retriever=mock_retriever
        )
        
        # Create a session with messages
        session = ConversationSession()
        session.add_message(ChatMessage(role=MessageRole.USER, content="Hello"))
        session.add_message(ChatMessage(role=MessageRole.ASSISTANT, content="Hi there!"))
        
        mock_session_manager.get_session.return_value = session
        
        history = agent.get_session_history("test_session", limit=10)
        
        assert len(history) == 2
        assert history[0]["role"] == "user"
        assert history[0]["content"] == "Hello"
        assert history[1]["role"] == "assistant"
        assert history[1]["content"] == "Hi there!"
    
    def test_delete_session(self, mock_session_manager, mock_tool_registry, mock_retriever):
        """Test session deletion"""
        agent = EnhancedAIAgent(
            session_manager=mock_session_manager,
            tool_registry=mock_tool_registry,
            retriever=mock_retriever
        )
        
        mock_session_manager.delete_session.return_value = True
        
        result = agent.delete_session("test_session")
        
        assert result is True
        mock_session_manager.delete_session.assert_called_once_with("test_session")
