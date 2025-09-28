"""
Integration tests for the complete AI Agent system
"""
import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, MagicMock, AsyncMock
import asyncio

from ai_agent_enhanced import EnhancedAIAgent
from core.session_manager import SessionManager, MessageRole, ChatMessage
from core.tool_registry import ToolRegistry
from core.exceptions import SessionNotFoundError, ToolExecutionError


class TestAIAgentIntegration:
    """Integration tests for the complete AI Agent system"""
    
    @pytest.fixture
    def temp_storage(self):
        """Create temporary storage directory"""
        temp_dir = Path(tempfile.mkdtemp())
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def session_manager(self, temp_storage):
        """Real session manager with temp storage"""
        manager = SessionManager()
        manager._storage_path = temp_storage
        return manager
    
    @pytest.fixture
    def tool_registry(self):
        """Real tool registry"""
        return ToolRegistry()
    
    @pytest.fixture
    def mock_retriever(self):
        """Mock RAG retriever"""
        retriever = MagicMock()
        retriever.query = AsyncMock()
        retriever.query.return_value = MagicMock(
            answer="Settlement analysis is a critical aspect of geotechnical engineering that involves predicting soil deformation under applied loads.",
            sources=["doc1.txt", "doc2.txt"]
        )
        return retriever
    
    @pytest.fixture
    def ai_agent(self, session_manager, tool_registry, mock_retriever):
        """Real AI Agent with dependencies"""
        return EnhancedAIAgent(
            session_manager=session_manager,
            tool_registry=tool_registry,
            retriever=mock_retriever
        )
    
    @pytest.mark.asyncio
    async def test_complete_conversation_flow(self, ai_agent: EnhancedAIAgent):
        """Test a complete conversation flow"""
        # Create session
        session_id = await ai_agent.create_session(user_id="integration_test")
        
        # Send greeting
        response1 = await ai_agent.process_message(
            session_id=session_id,
            message="Hello, I need help with geotechnical calculations",
            include_rag=True
        )
        
        assert response1["session_id"] == session_id
        assert "response" in response1
        assert response1["rag_context_used"] is True
        
        # Send settlement calculation request
        response2 = await ai_agent.process_message(
            session_id=session_id,
            message="Calculate settlement for a load of 750 kN with Young's modulus of 25000 kPa",
            include_rag=True
        )
        
        assert response2["session_id"] == session_id
        assert len(response2["tool_calls"]) > 0
        assert response2["tool_calls"][0]["status"] == "success"
        
        # Send bearing capacity calculation request
        response3 = await ai_agent.process_message(
            session_id=session_id,
            message="Now calculate bearing capacity for a 2.5m footing with 19 kN/m³ unit weight",
            include_rag=True
        )
        
        assert response3["session_id"] == session_id
        assert len(response3["tool_calls"]) > 0
        assert response3["tool_calls"][0]["status"] == "success"
        
        # Get session history
        history = ai_agent.get_session_history(session_id)
        
        # Should have system message + 3 user messages + 3 assistant messages
        assert len(history) == 7
        assert history[0]["role"] == "system"
        assert history[1]["role"] == "user"
        assert history[2]["role"] == "assistant"
    
    @pytest.mark.asyncio
    async def test_session_persistence_across_agents(self, session_manager, tool_registry, mock_retriever):
        """Test that sessions persist across different agent instances"""
        # Create first agent and session
        agent1 = EnhancedAIAgent(session_manager, tool_registry, mock_retriever)
        session_id = await agent1.create_session(user_id="persistence_test")
        
        # Send message with first agent
        await agent1.process_message(
            session_id=session_id,
            message="First message",
            include_rag=False
        )
        
        # Create second agent (simulating app restart)
        agent2 = EnhancedAIAgent(session_manager, tool_registry, mock_retriever)
        
        # Should be able to continue conversation with second agent
        response = await agent2.process_message(
            session_id=session_id,
            message="Second message from new agent instance",
            include_rag=False
        )
        
        assert response["session_id"] == session_id
        
        # History should contain both messages
        history = agent2.get_session_history(session_id)
        user_messages = [msg for msg in history if msg["role"] == "user"]
        assert len(user_messages) == 2
        assert user_messages[0]["content"] == "First message"
        assert user_messages[1]["content"] == "Second message from new agent instance"
    
    @pytest.mark.asyncio
    async def test_concurrent_sessions(self, ai_agent: EnhancedAIAgent):
        """Test handling multiple concurrent sessions"""
        # Create multiple sessions
        session_ids = []
        for i in range(5):
            session_id = await ai_agent.create_session(user_id=f"user_{i}")
            session_ids.append(session_id)
        
        # Send messages to all sessions concurrently
        async def send_message(session_id, message):
            return await ai_agent.process_message(
                session_id=session_id,
                message=message,
                include_rag=False
            )
        
        tasks = [
            send_message(session_id, f"Message to session {i}")
            for i, session_id in enumerate(session_ids)
        ]
        
        responses = await asyncio.gather(*tasks)
        
        # All responses should be successful
        assert len(responses) == 5
        for i, response in enumerate(responses):
            assert response["session_id"] == session_ids[i]
            assert "response" in response
        
        # Each session should have its own isolated history
        for i, session_id in enumerate(session_ids):
            history = ai_agent.get_session_history(session_id)
            user_messages = [msg for msg in history if msg["role"] == "user"]
            assert len(user_messages) == 1
            assert user_messages[0]["content"] == f"Message to session {i}"
    
    @pytest.mark.asyncio
    async def test_error_handling_integration(self, ai_agent: EnhancedAIAgent):
        """Test error handling across the system"""
        # Test with non-existent session
        with pytest.raises(SessionNotFoundError):
            await ai_agent.process_message(
                session_id="non-existent-session",
                message="Test message"
            )
        
        # Test tool error handling
        session_id = await ai_agent.create_session()
        
        # Mock tool registry to raise error
        with patch.object(ai_agent.tool_registry, 'call_tool') as mock_call:
            mock_call.return_value = {
                "status": "error",
                "tool": "calculate_settlement",
                "error": "Invalid parameters"
            }
            
            response = await ai_agent.process_message(
                session_id=session_id,
                message="Calculate settlement for invalid parameters",
                include_rag=False
            )
            
            # Should handle tool error gracefully
            assert "response" in response
            assert len(response["tool_calls"]) > 0
            assert response["tool_calls"][0]["status"] == "error"
    
    @pytest.mark.asyncio
    async def test_rag_integration(self, ai_agent: EnhancedAIAgent):
        """Test RAG integration in conversations"""
        session_id = await ai_agent.create_session()
        
        # Message that should trigger RAG
        response = await ai_agent.process_message(
            session_id=session_id,
            message="What is settlement analysis in geotechnical engineering?",
            include_rag=True
        )
        
        assert response["rag_context_used"] is True
        ai_agent.retriever.query.assert_called_once()
        
        # Message without RAG
        response = await ai_agent.process_message(
            session_id=session_id,
            message="Hello",
            include_rag=False
        )
        
        assert response["rag_context_used"] is False
    
    @pytest.mark.asyncio
    async def test_tool_calling_integration(self, ai_agent: EnhancedAIAgent):
        """Test tool calling integration"""
        session_id = await ai_agent.create_session()
        
        # Test settlement calculation
        response = await ai_agent.process_message(
            session_id=session_id,
            message="Calculate settlement for 1000 kN load and 40000 kPa modulus",
            include_rag=False
        )
        
        assert len(response["tool_calls"]) > 0
        tool_call = response["tool_calls"][0]
        assert tool_call["status"] == "success"
        assert tool_call["tool"] == "calculate_settlement"
        assert "result" in tool_call
        assert "immediate_settlement_mm" in tool_call["result"]["results"]
        
        # Test bearing capacity calculation
        response = await ai_agent.process_message(
            session_id=session_id,
            message="Calculate bearing capacity for 3m diameter footing",
            include_rag=False
        )
        
        assert len(response["tool_calls"]) > 0
        tool_call = response["tool_calls"][0]
        assert tool_call["status"] == "success"
        assert tool_call["tool"] == "calculate_bearing_capacity"
        assert "ultimate_bearing_capacity_kPa" in tool_call["result"]["results"]
    
    @pytest.mark.asyncio
    async def test_message_history_context(self, ai_agent: EnhancedAIAgent):
        """Test that conversation history provides context"""
        session_id = await ai_agent.create_session()
        
        # Send initial context
        await ai_agent.process_message(
            session_id=session_id,
            message="I'm working on a foundation project with clay soil",
            include_rag=False
        )
        
        # Follow-up message that depends on context
        response = await ai_agent.process_message(
            session_id=session_id,
            message="What settlement calculation method should I use?",
            include_rag=True
        )
        
        # Should have access to previous context
        history = ai_agent.get_session_history(session_id)
        user_messages = [msg for msg in history if msg["role"] == "user"]
        assert len(user_messages) == 2
        assert "clay soil" in user_messages[0]["content"]
        assert "settlement calculation" in user_messages[1]["content"]
    
    def test_session_cleanup_integration(self, ai_agent: EnhancedAIAgent):
        """Test session cleanup functionality"""
        # Create multiple sessions
        sessions = []
        for i in range(3):
            session = ai_agent.session_manager.create_session(user_id=f"cleanup_test_{i}")
            sessions.append(session)
        
        # Mark some as expired
        from datetime import datetime, timedelta
        sessions[1].expires_at = datetime.utcnow() - timedelta(hours=1)
        ai_agent.session_manager.update_session(sessions[1])
        
        # Run cleanup
        cleaned = ai_agent.session_manager.cleanup_expired_sessions()
        
        assert cleaned == 1
        
        # Active sessions should remain
        assert ai_agent.session_manager.get_session(sessions[0].session_id) is not None
        assert ai_agent.session_manager.get_session(sessions[2].session_id) is not None
        
        # Expired session should be gone
        assert ai_agent.session_manager.get_session(sessions[1].session_id) is None
    
    @pytest.mark.asyncio
    async def test_complex_conversation_scenario(self, ai_agent: EnhancedAIAgent):
        """Test a complex conversation scenario"""
        session_id = await ai_agent.create_session(user_id="complex_scenario")
        
        # Step 1: General question
        response1 = await ai_agent.process_message(
            session_id=session_id,
            message="I need to design a foundation for a building. Can you help?",
            include_rag=True
        )
        
        assert response1["rag_context_used"] is True
        
        # Step 2: Specific parameters
        await ai_agent.process_message(
            session_id=session_id,
            message="The building will have a load of 800 kN and I'm using soil with Young's modulus of 35000 kPa",
            include_rag=False
        )
        
        # Step 3: Settlement calculation
        response3 = await ai_agent.process_message(
            session_id=session_id,
            message="Calculate the expected settlement",
            include_rag=False
        )
        
        assert len(response3["tool_calls"]) > 0
        settlement_result = response3["tool_calls"][0]
        assert settlement_result["status"] == "success"
        
        # Step 4: Bearing capacity for different footing size
        response4 = await ai_agent.process_message(
            session_id=session_id,
            message="Now check bearing capacity for a 2m diameter circular footing at 2m depth",
            include_rag=False
        )
        
        assert len(response4["tool_calls"]) > 0
        bearing_result = response4["tool_calls"][0]
        assert bearing_result["status"] == "success"
        
        # Step 5: Ask for summary
        response5 = await ai_agent.process_message(
            session_id=session_id,
            message="Can you summarize the calculations we've done?",
            include_rag=False
        )
        
        # Should reference previous calculations
        assert "settlement" in response5["response"].lower()
        
        # Verify complete history
        history = ai_agent.get_session_history(session_id)
        user_messages = [msg for msg in history if msg["role"] == "user"]
        assert len(user_messages) == 5
        
        # Check that tool results are preserved in conversation
        assistant_messages = [msg for msg in history if msg["role"] == "assistant"]
        tool_mentions = sum(
            1 for msg in assistant_messages 
            if "settlement" in msg["content"].lower() or "bearing" in msg["content"].lower()
        )
        assert tool_mentions >= 2


class TestSystemBoundaries:
    """Test system boundaries and edge cases"""
    
    @pytest.fixture
    def ai_agent(self):
        """AI Agent with real components for boundary testing"""
        return EnhancedAIAgent()
    
    @pytest.mark.asyncio
    async def test_maximum_sessions(self, ai_agent: EnhancedAIAgent):
        """Test handling of many sessions"""
        session_ids = []
        
        # Create many sessions
        for i in range(50):
            session_id = await ai_agent.create_session(user_id=f"stress_test_{i}")
            session_ids.append(session_id)
        
        # All should be retrievable
        for session_id in session_ids:
            session = ai_agent.session_manager.get_session(session_id)
            assert session is not None
        
        # Should be able to process messages in random sessions
        import random
        sample_sessions = random.sample(session_ids, 10)
        
        for session_id in sample_sessions:
            response = await ai_agent.process_message(
                session_id=session_id,
                message="Test message",
                include_rag=False
            )
            assert response["session_id"] == session_id
    
    @pytest.mark.asyncio
    async def test_long_conversation_history(self, ai_agent: EnhancedAIAgent):
        """Test handling of long conversation histories"""
        session_id = await ai_agent.create_session()
        
        # Send many messages
        for i in range(100):
            await ai_agent.process_message(
                session_id=session_id,
                message=f"Message number {i}",
                include_rag=False
            )
        
        # Should still work
        response = await ai_agent.process_message(
            session_id=session_id,
            message="Final test message",
            include_rag=False
        )
        
        assert response["session_id"] == session_id
        
        # History should be complete
        history = ai_agent.get_session_history(session_id)
        user_messages = [msg for msg in history if msg["role"] == "user"]
        assert len(user_messages) == 101  # 100 + final message
    
    @pytest.mark.asyncio
    async def test_invalid_tool_parameters(self, ai_agent: EnhancedAIAgent):
        """Test handling of invalid tool parameters"""
        session_id = await ai_agent.create_session()
        
        # Message that would trigger tool with invalid params
        response = await ai_agent.process_message(
            session_id=session_id,
            message="Calculate settlement with negative load",
            include_rag=False
        )
        
        # Should handle gracefully
        assert "response" in response
        # May or may not have tool calls depending on implementation
    
    def test_memory_usage_with_many_messages(self, ai_agent: EnhancedAIAgent):
        """Test memory usage doesn't grow excessively"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss
        
        session = ai_agent.session_manager.create_session()
        
        # Add many messages
        for i in range(1000):
            message = ChatMessage(role=MessageRole.USER, content=f"Test message {i}")
            session.add_message(message)
        
        ai_agent.session_manager.update_session(session)
        
        final_memory = process.memory_info().rss
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable (less than 100MB for 1000 messages)
        assert memory_increase < 100 * 1024 * 1024
