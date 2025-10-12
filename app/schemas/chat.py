from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid

class Message(BaseModel):
    id: str
    role: str
    content: str
    timestamp: datetime

    class Config:
        from_attributes = True

class ToolLog(BaseModel):
    id: str
    tool_name: str
    input: str
    output: str
    timestamp: datetime

    class Config:
        from_attributes = True

class RetrievedDoc(BaseModel):
    id: str
    doc_id: str
    snippet: str
    source: str
    confidence: float

    class Config:
        from_attributes = True

class RagResult(BaseModel):
    """RAG result returned in chat response"""
    id: int
    score: float
    source: str
    content: Optional[str] = None

class ToolExecution(BaseModel):
    """Tool execution details returned in chat response"""
    tool_name: str
    tool_input: Dict[str, Any]
    tool_output: str
    execution_order: int

class ChatSessionBase(BaseModel):
    pass

class ChatSessionCreate(ChatSessionBase):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))

class ChatSession(ChatSessionBase):
    """Basic session info without messages"""
    id: str
    created_at: datetime

    class Config:
        from_attributes = True

class SessionWithMessages(ChatSession):
    """Full session details with messages and metadata"""
    messages: List[Message] = []
    tool_logs: List[ToolLog] = []
    retrieved_docs: List[RetrievedDoc] = []

    class Config:
        from_attributes = True

class ChatMessage(BaseModel):
    """Simple message format for chat history"""
    role: str
    content: str

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    session_id: str
    response: str
    tool_used: str  # "none", "calculation", or "rag"
    rag_results: Optional[List[RagResult]] = None
    tools_executed: Optional[List[ToolExecution]] = None


