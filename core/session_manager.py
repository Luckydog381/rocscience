"""
Session management for AI Agent conversations
"""
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum
import json
from pathlib import Path

from pydantic import BaseModel, Field


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant" 
    SYSTEM = "system"
    TOOL = "tool"


class ChatMessage(BaseModel):
    role: MessageRole
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    tool_calls: Optional[List[Dict[str, Any]]] = None
    tool_call_id: Optional[str] = None


class SessionStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive" 
    EXPIRED = "expired"
    ARCHIVED = "archived"


class ConversationSession(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: Optional[str] = None
    status: SessionStatus = SessionStatus.ACTIVE
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    messages: List[ChatMessage] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    def add_message(self, message: ChatMessage) -> None:
        """Add a message to the conversation"""
        self.messages.append(message)
        self.updated_at = datetime.utcnow()
    
    def get_messages(self, limit: Optional[int] = None) -> List[ChatMessage]:
        """Get messages, optionally limited"""
        if limit:
            return self.messages[-limit:]
        return self.messages
    
    def is_expired(self) -> bool:
        """Check if session is expired"""
        if self.expires_at and datetime.utcnow() > self.expires_at:
            return True
        return False
    
    def extend_expiry(self, hours: int = 24) -> None:
        """Extend session expiry"""
        self.expires_at = datetime.utcnow() + timedelta(hours=hours)
        self.updated_at = datetime.utcnow()


class SessionManager:
    """In-memory session manager (replace with database in production)"""
    
    def __init__(self, default_expiry_hours: int = 24):
        self._sessions: Dict[str, ConversationSession] = {}
        self.default_expiry_hours = default_expiry_hours
        self._storage_path = Path("data/sessions")
        self._storage_path.mkdir(exist_ok=True)
    
    def create_session(self, user_id: Optional[str] = None) -> ConversationSession:
        """Create a new conversation session"""
        session = ConversationSession(user_id=user_id)
        session.extend_expiry(self.default_expiry_hours)
        
        # Add system message
        system_message = ChatMessage(
            role=MessageRole.SYSTEM,
            content="You are a helpful AI assistant specializing in geotechnical engineering. You can help with calculations, provide information from documentation, and answer questions about settlement analysis, bearing capacity, and other geotechnical topics."
        )
        session.add_message(system_message)
        
        self._sessions[session.session_id] = session
        self._save_session(session)
        
        return session
    
    def get_session(self, session_id: str) -> Optional[ConversationSession]:
        """Get a session by ID"""
        if session_id in self._sessions:
            session = self._sessions[session_id]
            if session.is_expired():
                session.status = SessionStatus.EXPIRED
                return None
            return session
        
        # Try to load from storage
        session = self._load_session(session_id)
        if session and not session.is_expired():
            self._sessions[session_id] = session
            return session
        
        return None
    
    def update_session(self, session: ConversationSession) -> None:
        """Update a session"""
        session.updated_at = datetime.utcnow()
        self._sessions[session.session_id] = session
        self._save_session(session)
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a session"""
        if session_id in self._sessions:
            del self._sessions[session_id]
            
        # Delete from storage
        session_file = self._storage_path / f"{session_id}.json"
        if session_file.exists():
            session_file.unlink()
            return True
        
        return False
    
    def add_message_to_session(self, session_id: str, message: ChatMessage) -> bool:
        """Add a message to a session"""
        session = self.get_session(session_id)
        if session:
            session.add_message(message)
            self.update_session(session)
            return True
        return False
    
    def cleanup_expired_sessions(self) -> int:
        """Remove expired sessions"""
        expired_count = 0
        expired_sessions = []
        
        for session_id, session in self._sessions.items():
            if session.is_expired():
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            self.delete_session(session_id)
            expired_count += 1
        
        return expired_count
    
    def list_sessions(self, user_id: Optional[str] = None, status: Optional[str] = None) -> List[ConversationSession]:
        """List all sessions with optional filtering"""
        # First, load all sessions from storage
        self._load_all_sessions()
        
        sessions = list(self._sessions.values())
        
        # Filter by user_id if provided
        if user_id:
            sessions = [s for s in sessions if s.user_id == user_id]
        
        # Filter by status if provided
        if status:
            sessions = [s for s in sessions if s.status.value == status]
        
        # Sort by created_at descending (newest first)
        sessions.sort(key=lambda x: x.created_at, reverse=True)
        
        return sessions
    
    def _load_all_sessions(self) -> None:
        """Load all sessions from storage into memory"""
        try:
            for session_file in self._storage_path.glob("*.json"):
                session_id = session_file.stem
                if session_id not in self._sessions:
                    session = self._load_session(session_id)
                    if session:
                        self._sessions[session_id] = session
        except Exception as e:
            # In production, log this error
            pass
    
    def _save_session(self, session: ConversationSession) -> None:
        """Save session to disk"""
        session_file = self._storage_path / f"{session.session_id}.json"
        try:
            with open(session_file, 'w') as f:
                json.dump(session.model_dump(), f, default=str, indent=2)
        except Exception as e:
            # In production, log this error
            pass
    
    def _load_session(self, session_id: str) -> Optional[ConversationSession]:
        """Load session from disk"""
        session_file = self._storage_path / f"{session_id}.json"
        
        if not session_file.exists():
            return None
        
        try:
            with open(session_file, 'r') as f:
                data = json.load(f)
                # Convert datetime strings back to datetime objects
                for msg_data in data.get('messages', []):
                    if 'timestamp' in msg_data:
                        msg_data['timestamp'] = datetime.fromisoformat(msg_data['timestamp'])
                
                return ConversationSession.model_validate(data)
        except Exception as e:
            # In production, log this error
            return None


# Global session manager
_session_manager: Optional[SessionManager] = None


def get_session_manager() -> SessionManager:
    """Get the global session manager"""
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager
