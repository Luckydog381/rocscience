"""
Agent API Request/Response Schemas
"""
from pydantic import BaseModel, Field
from typing import Optional


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=10000, description="User message")
    session_id: Optional[str] = Field(None, description="Session ID (creates new if not provided)")
    include_rag: bool = Field(True, description="Whether to include RAG context retrieval")
    max_tool_calls: int = Field(3, ge=0, le=10, description="Maximum number of tool calls allowed")


class CreateSessionRequest(BaseModel):
    user_id: Optional[str] = Field(None, description="Optional user identifier")


class SessionHistoryRequest(BaseModel):
    limit: Optional[int] = Field(None, ge=1, le=100, description="Limit number of messages returned")


class ListSessionsRequest(BaseModel):
    user_id: Optional[str] = Field(None, description="Filter sessions by user ID")
    limit: Optional[int] = Field(20, ge=1, le=100, description="Limit number of sessions returned")
    offset: Optional[int] = Field(0, ge=0, description="Number of sessions to skip")
    status: Optional[str] = Field(None, description="Filter by session status")