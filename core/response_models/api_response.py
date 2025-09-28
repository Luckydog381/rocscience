"""
Base API response models and utilities
"""
from typing import Any, Dict, List, Optional, Generic, TypeVar
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum

T = TypeVar('T')


class ResponseStatus(str, Enum):
    """Response status enumeration"""
    SUCCESS = "success"
    ERROR = "error"
    WARNING = "warning"


class PaginationInfo(BaseModel):
    """Pagination metadata"""
    page: int = 1
    page_size: int = 20
    total_items: int = 0
    total_pages: int = 0
    has_next: bool = False
    has_previous: bool = False


class APIResponse(BaseModel, Generic[T]):
    """Standard API response wrapper"""
    status: ResponseStatus
    message: str
    data: Optional[T] = None
    errors: Optional[List[Dict[str, Any]]] = None
    metadata: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# Helper functions for creating responses
def success_response(data: Any = None, message: str = "Success", metadata: Dict[str, Any] = None) -> APIResponse:
    """Create a success response"""
    return APIResponse(
        status=ResponseStatus.SUCCESS,
        message=message,
        data=data,
        metadata=metadata or {}
    )


def error_response(message: str, error_code: str = "INTERNAL_ERROR", errors: List[Dict[str, Any]] = None) -> APIResponse:
    """Create an error response"""
    return APIResponse(
        status=ResponseStatus.ERROR,
        message=message,
        data=None,
        errors=errors or [],
        metadata={"error_code": error_code}
    )


def warning_response(data: Any = None, message: str = "Warning", metadata: Dict[str, Any] = None) -> APIResponse:
    """Create a warning response"""
    return APIResponse(
        status=ResponseStatus.WARNING,
        message=message,
        data=data,
        metadata=metadata or {}
    )
