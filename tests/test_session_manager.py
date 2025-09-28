"""
Tests for Session Manager functionality
"""
import pytest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

from core.session_manager import (
    SessionManager,
    ConversationSession,
    ChatMessage,
    MessageRole,
    SessionStatus,
    get_session_manager
)


class TestConversationSession:
    """Test ConversationSession model"""
    
    def test_session_creation(self):
        """Test creating a new session"""
        session = ConversationSession()
        
        assert session.session_id is not None
        assert session.status == SessionStatus.ACTIVE
        assert session.created_at is not None
        assert session.updated_at is not None
        assert len(session.messages) == 0
        assert session.user_id is None
    
    def test_session_with_user_id(self):
        """Test creating a session with user ID"""
        session = ConversationSession(user_id="test_user")
        
        assert session.user_id == "test_user"
    
    def test_add_message(self):
        """Test adding messages to a session"""
        session = ConversationSession()
        message = ChatMessage(role=MessageRole.USER, content="Hello")
        
        session.add_message(message)
        
        assert len(session.messages) == 1
        assert session.messages[0].content == "Hello"
        assert session.messages[0].role == MessageRole.USER
    
    def test_get_messages_with_limit(self):
        """Test getting messages with limit"""
        session = ConversationSession()
        
        # Add multiple messages
        for i in range(5):
            message = ChatMessage(role=MessageRole.USER, content=f"Message {i}")
            session.add_message(message)
        
        # Get limited messages
        recent_messages = session.get_messages(limit=3)
        
        assert len(recent_messages) == 3
        # Should return the most recent messages
        assert recent_messages[0].content == "Message 2"  # 3rd from end
        assert recent_messages[2].content == "Message 4"  # Most recent
    
    def test_session_expiry(self):
        """Test session expiry functionality"""
        session = ConversationSession()
        
        # New session should not be expired
        assert not session.is_expired()
        
        # Set expiry in the past
        session.expires_at = datetime.utcnow() - timedelta(hours=1)
        assert session.is_expired()
        
        # Extend expiry
        session.extend_expiry(hours=2)
        assert not session.is_expired()
    
    def test_conversation_context(self):
        """Test getting conversation context"""
        session = ConversationSession()
        
        # Add messages
        session.add_message(ChatMessage(role=MessageRole.USER, content="Question 1"))
        session.add_message(ChatMessage(role=MessageRole.ASSISTANT, content="Answer 1"))
        session.add_message(ChatMessage(role=MessageRole.USER, content="Question 2"))
        
        context = session.get_conversation_context()
        
        assert len(context) == 3
        assert context[0]["role"] == "user"
        assert context[0]["content"] == "Question 1"
        assert context[1]["role"] == "assistant"
        assert context[1]["content"] == "Answer 1"


class TestSessionManager:
    """Test SessionManager functionality"""
    
    @pytest.fixture
    def temp_storage(self):
        """Create temporary storage directory"""
        temp_dir = Path(tempfile.mkdtemp())
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def session_manager(self, temp_storage):
        """Create session manager with temporary storage"""
        manager = SessionManager()
        manager._storage_path = temp_storage
        return manager
    
    def test_create_session(self, session_manager: SessionManager):
        """Test creating a new session"""
        session = session_manager.create_session(user_id="test_user")
        
        assert session.user_id == "test_user"
        assert session.status == SessionStatus.ACTIVE
        assert len(session.messages) == 1  # Should have system message
        assert session.messages[0].role == MessageRole.SYSTEM
        
        # Should be stored in manager
        retrieved = session_manager.get_session(session.session_id)
        assert retrieved is not None
        assert retrieved.session_id == session.session_id
    
    def test_get_nonexistent_session(self, session_manager: SessionManager):
        """Test getting a non-existent session"""
        session = session_manager.get_session("nonexistent-id")
        assert session is None
    
    def test_update_session(self, session_manager: SessionManager):
        """Test updating a session"""
        # Create session
        session = session_manager.create_session()
        original_updated_at = session.updated_at
        
        # Add message and update
        message = ChatMessage(role=MessageRole.USER, content="Test message")
        session.add_message(message)
        session_manager.update_session(session)
        
        # Check that updated_at changed
        assert session.updated_at > original_updated_at
        
        # Retrieve and verify
        retrieved = session_manager.get_session(session.session_id)
        assert len(retrieved.messages) == 2  # System + user message
    
    def test_delete_session(self, session_manager: SessionManager):
        """Test deleting a session"""
        # Create session
        session = session_manager.create_session()
        session_id = session.session_id
        
        # Verify it exists
        assert session_manager.get_session(session_id) is not None
        
        # Delete it
        result = session_manager.delete_session(session_id)
        assert result is True
        
        # Verify it's gone
        assert session_manager.get_session(session_id) is None
        
        # Deleting non-existent session should return False
        result = session_manager.delete_session(session_id)
        assert result is False
    
    def test_add_message_to_session(self, session_manager: SessionManager):
        """Test adding message to session via manager"""
        # Create session
        session = session_manager.create_session()
        session_id = session.session_id
        
        # Add message via manager
        message = ChatMessage(role=MessageRole.USER, content="Test message")
        result = session_manager.add_message_to_session(session_id, message)
        
        assert result is True
        
        # Verify message was added
        retrieved = session_manager.get_session(session_id)
        assert len(retrieved.messages) == 2  # System + user message
        assert retrieved.messages[-1].content == "Test message"
        
        # Adding to non-existent session should return False
        result = session_manager.add_message_to_session("nonexistent", message)
        assert result is False
    
    def test_cleanup_expired_sessions(self, session_manager: SessionManager):
        """Test cleaning up expired sessions"""
        # Create sessions
        active_session = session_manager.create_session()
        expired_session = session_manager.create_session()
        
        # Make one session expired
        expired_session.expires_at = datetime.utcnow() - timedelta(hours=1)
        session_manager.update_session(expired_session)
        
        # Run cleanup
        cleaned_count = session_manager.cleanup_expired_sessions()
        
        assert cleaned_count == 1
        
        # Active session should still exist
        assert session_manager.get_session(active_session.session_id) is not None
        
        # Expired session should be gone
        assert session_manager.get_session(expired_session.session_id) is None
    
    def test_session_persistence(self, session_manager: SessionManager):
        """Test session persistence to disk"""
        # Create session with messages
        session = session_manager.create_session(user_id="test_user")
        message = ChatMessage(role=MessageRole.USER, content="Persisted message")
        session.add_message(message)
        session_manager.update_session(session)
        
        # Create new manager with same storage path
        new_manager = SessionManager()
        new_manager._storage_path = session_manager._storage_path
        
        # Should be able to load the session
        loaded_session = new_manager.get_session(session.session_id)
        
        assert loaded_session is not None
        assert loaded_session.user_id == "test_user"
        assert len(loaded_session.messages) == 2  # System + user message
        assert loaded_session.messages[-1].content == "Persisted message"
    
    def test_session_file_corruption_handling(self, session_manager: SessionManager):
        """Test handling of corrupted session files"""
        # Create a session
        session = session_manager.create_session()
        session_id = session.session_id
        
        # Corrupt the session file
        session_file = session_manager._storage_path / f"{session_id}.json"
        with open(session_file, 'w') as f:
            f.write("invalid json content")
        
        # Clear in-memory cache
        session_manager._sessions.clear()
        
        # Should handle corruption gracefully
        loaded_session = session_manager.get_session(session_id)
        assert loaded_session is None


class TestChatMessage:
    """Test ChatMessage model"""
    
    def test_message_creation(self):
        """Test creating a chat message"""
        message = ChatMessage(role=MessageRole.USER, content="Hello world")
        
        assert message.role == MessageRole.USER
        assert message.content == "Hello world"
        assert message.timestamp is not None
        assert isinstance(message.metadata, dict)
        assert message.tool_calls is None
        assert message.tool_call_id is None
    
    def test_message_with_tool_calls(self):
        """Test message with tool calls"""
        tool_calls = [{"name": "test_tool", "arguments": {"param": "value"}}]
        message = ChatMessage(
            role=MessageRole.ASSISTANT,
            content="I'll use a tool",
            tool_calls=tool_calls
        )
        
        assert message.tool_calls == tool_calls
    
    def test_message_with_metadata(self):
        """Test message with metadata"""
        metadata = {"source": "test", "confidence": 0.95}
        message = ChatMessage(
            role=MessageRole.ASSISTANT,
            content="Response with metadata",
            metadata=metadata
        )
        
        assert message.metadata == metadata


class TestMessageRole:
    """Test MessageRole enum"""
    
    def test_all_roles_defined(self):
        """Test that all required roles are defined"""
        assert MessageRole.USER == "user"
        assert MessageRole.ASSISTANT == "assistant"
        assert MessageRole.SYSTEM == "system"
        assert MessageRole.TOOL == "tool"


class TestSessionStatus:
    """Test SessionStatus enum"""
    
    def test_all_statuses_defined(self):
        """Test that all required statuses are defined"""
        assert SessionStatus.ACTIVE == "active"
        assert SessionStatus.INACTIVE == "inactive"
        assert SessionStatus.EXPIRED == "expired"
        assert SessionStatus.ARCHIVED == "archived"


class TestGlobalSessionManager:
    """Test the global session manager singleton"""
    
    def test_get_global_session_manager(self):
        """Test getting the global session manager"""
        manager1 = get_session_manager()
        manager2 = get_session_manager()
        
        # Should be the same instance
        assert manager1 is manager2
    
    def test_global_manager_functionality(self):
        """Test that global manager works correctly"""
        manager = get_session_manager()
        
        # Should be able to create sessions
        session = manager.create_session(user_id="global_test")
        assert session.user_id == "global_test"
        
        # Should be able to retrieve sessions
        retrieved = manager.get_session(session.session_id)
        assert retrieved is not None
        assert retrieved.session_id == session.session_id


class TestSessionManagerConcurrency:
    """Test session manager under concurrent access"""
    
    @pytest.fixture
    def session_manager(self):
        """Session manager for concurrency tests"""
        return SessionManager()
    
    def test_concurrent_session_creation(self, session_manager: SessionManager):
        """Test concurrent session creation"""
        import threading
        import time
        
        sessions_created = []
        
        def create_sessions():
            for i in range(10):
                session = session_manager.create_session(user_id=f"user_{threading.current_thread().ident}_{i}")
                sessions_created.append(session.session_id)
                time.sleep(0.01)  # Small delay
        
        # Create multiple threads
        threads = []
        for _ in range(3):
            thread = threading.Thread(target=create_sessions)
            threads.append(thread)
        
        # Start all threads
        for thread in threads:
            thread.start()
        
        # Wait for completion
        for thread in threads:
            thread.join()
        
        # All sessions should be created and unique
        assert len(sessions_created) == 30
        assert len(set(sessions_created)) == 30  # All should be unique
    
    def test_session_update_race_condition(self, session_manager: SessionManager):
        """Test handling of race conditions during updates"""
        session = session_manager.create_session()
        session_id = session.session_id
        
        def add_messages():
            for i in range(5):
                message = ChatMessage(
                    role=MessageRole.USER, 
                    content=f"Message from thread {threading.current_thread().ident} - {i}"
                )
                session_manager.add_message_to_session(session_id, message)
        
        # Create multiple threads adding messages
        threads = []
        for _ in range(3):
            thread = threading.Thread(target=add_messages)
            threads.append(thread)
        
        for thread in threads:
            thread.start()
        
        for thread in threads:
            thread.join()
        
        # Should have system message + 15 user messages (3 threads × 5 messages)
        final_session = session_manager.get_session(session_id)
        assert len(final_session.messages) == 16
