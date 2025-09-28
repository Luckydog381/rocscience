"""
Error response models
"""
from typing import Any, Dict, List, Optional
from datetime import datetime
from pydantic import BaseModel, Field

from .api_response import ResponseStatus


class ErrorDetail(BaseModel):
    """Detailed error information"""
    error_code: str
    message: str
    field: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class ErrorResponse(BaseModel):
    """Standard error response"""
    status: ResponseStatus = ResponseStatus.ERROR
    message: str
    error_code: str
    errors: List[ErrorDetail] = []
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    trace_id: Optional[str] = None
