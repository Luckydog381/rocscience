"""
Standard API response models for consistent response formatting
"""
from typing import Any, Dict, List, Optional, Generic, TypeVar
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum

T = TypeVar('T')


class ResponseStatus(str, Enum):
    SUCCESS = "success"
    ERROR = "error"
    WARNING = "warning"


class APIResponse(BaseModel, Generic[T]):
    """Standard API response wrapper"""
    status: ResponseStatus
    message: str
    data: Optional[T] = None
    errors: Optional[List[Dict[str, Any]]] = None
    metadata: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class PaginationInfo(BaseModel):
    """Pagination metadata"""
    page: int = 1
    page_size: int = 20
    total_items: int = 0
    total_pages: int = 0
    has_next: bool = False
    has_previous: bool = False


class PaginatedResponse(APIResponse[T]):
    """Paginated API response"""
    pagination: Optional[PaginationInfo] = None


# Chat/AI Agent response models
class ChatMessageResponse(BaseModel):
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
    session_id: str
    created_at: datetime
    message_count: int
    status: str


class ChatResponse(BaseModel):
    session_id: str
    response: str
    tool_calls: List[Dict[str, Any]] = []
    tool_calls_detailed: List[DetailedToolCall] = []
    rag_context_used: bool = False
    message_count: int = 0
    processing_time: float = 0.0


class SessionHistoryResponse(BaseModel):
    session_id: str
    messages: List[ChatMessageResponse]
    total_messages: int


class SessionListResponse(BaseModel):
    sessions: List[SessionInfo]
    total_sessions: int
    pagination: Optional[PaginationInfo] = None


# Tool response models
class ToolCallResponse(BaseModel):
    tool_name: str
    status: ResponseStatus
    arguments: Dict[str, Any]
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    execution_time: Optional[float] = None
    tool_category: Optional[str] = None
    description: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# Health check response
class HealthCheckResponse(BaseModel):
    status: str
    timestamp: datetime
    version: str = "1.0.0"
    services: Dict[str, str] = {}
    uptime_seconds: Optional[float] = None


# Error response details
class ErrorDetail(BaseModel):
    error_code: str
    message: str
    field: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class ErrorResponse(BaseModel):
    status: ResponseStatus = ResponseStatus.ERROR
    message: str
    error_code: str
    errors: List[ErrorDetail] = []
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    trace_id: Optional[str] = None


# Helper functions for creating responses
def success_response(data: Any = None, message: str = "Success", metadata: Dict[str, Any] = None) -> APIResponse:
    """Create a success response"""
    return APIResponse(
        status=ResponseStatus.SUCCESS,
        message=message,
        data=data,
        metadata=metadata or {}
    )


def error_response(message: str, error_code: str = "INTERNAL_ERROR", errors: List[ErrorDetail] = None) -> ErrorResponse:
    """Create an error response"""
    return ErrorResponse(
        message=message,
        error_code=error_code,
        errors=errors or []
    )


def warning_response(data: Any = None, message: str = "Warning", metadata: Dict[str, Any] = None) -> APIResponse:
    """Create a warning response"""
    return APIResponse(
        status=ResponseStatus.WARNING,
        message=message,
        data=data,
        metadata=metadata or {}
    )
