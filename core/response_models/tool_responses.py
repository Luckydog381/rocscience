"""
Tool-related response models
"""
from typing import Any, Dict, Optional
from pydantic import BaseModel

from .api_response import ResponseStatus


class ToolCallResponse(BaseModel):
    """Response model for tool calls"""
    tool_name: str
    status: ResponseStatus
    arguments: Dict[str, Any]
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    execution_time: Optional[float] = None
