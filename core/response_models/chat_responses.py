"""
Chat and AI Agent specific response models
"""
from typing import Any, Dict, List, Optional
from datetime import datetime
from pydantic import BaseModel

from .api_response import ResponseStatus, PaginationInfo


class ChatMessageResponse(BaseModel):
    """Response model for individual chat messages"""
    role: str
    content: str
    timestamp: datetime
    metadata: Optional[Dict[str, Any]] = None


class DetailedToolCall(BaseModel):
    """Detailed tool call information for frontend display"""
    tool_name: str
    tool_category: str
    description: str
    parameters: Dict[str, Any]
    result: Optional[Dict[str, Any]] = None
    status: str  # success, error
    error_message: Optional[str] = None
    execution_time_ms: float
    timestamp: datetime


class SessionInfo(BaseModel):
    """Basic session information"""
    session_id: str
    created_at: datetime
    message_count: int
    status: str


class ChatResponse(BaseModel):
    """Response model for chat interactions"""
    session_id: str
    response: str
    sources: List[Dict[str, Any]] = []  # Include sources for confidence scores
    tool_calls: List[Dict[str, Any]] = []
    tool_calls_detailed: List[DetailedToolCall] = []
    rag_context_used: bool = False
    message_count: int = 0
    processing_time: float = 0.0


class SessionHistoryResponse(BaseModel):
    """Response model for session history"""
    session_id: str
    messages: List[ChatMessageResponse]
    total_messages: int


class SessionListResponse(BaseModel):
    """Response model for listing sessions"""
    sessions: List[SessionInfo]
    total_sessions: int
    pagination: Optional[PaginationInfo] = None
