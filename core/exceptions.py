"""
Core exceptions for the Rocscience AI Agent application
"""
from typing import Optional, Dict, Any
from fastapi import HTTPException


class BaseAgentException(Exception):
    """Base exception for all agent-related errors"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class ToolExecutionError(BaseAgentException):
    """Raised when a tool fails to execute"""
    pass


class RAGRetrievalError(BaseAgentException):
    """Raised when RAG retrieval fails"""
    pass


class SessionNotFoundError(BaseAgentException):
    """Raised when a session is not found"""
    pass


class ValidationError(BaseAgentException):
    """Raised when input validation fails"""
    pass


class ConfigurationError(BaseAgentException):
    """Raised when configuration is invalid"""
    pass


# HTTP Exception mappings
class AgentHTTPException(HTTPException):
    """Custom HTTP exception with structured error response"""
    
    def __init__(
        self,
        status_code: int,
        message: str,
        error_code: str,
        details: Optional[Dict[str, Any]] = None
    ):
        self.error_code = error_code
        self.details = details or {}
        
        detail = {
            "error_code": error_code,
            "message": message,
            "details": self.details
        }
        
        super().__init__(status_code=status_code, detail=detail)


def map_exception_to_http(exception: BaseAgentException) -> AgentHTTPException:
    """Map internal exceptions to HTTP exceptions"""
    
    mapping = {
        ToolExecutionError: (500, "TOOL_EXECUTION_ERROR"),
        RAGRetrievalError: (500, "RAG_RETRIEVAL_ERROR"),
        SessionNotFoundError: (404, "SESSION_NOT_FOUND"),
        ValidationError: (400, "VALIDATION_ERROR"),
        ConfigurationError: (500, "CONFIGURATION_ERROR"),
    }
    
    status_code, error_code = mapping.get(type(exception), (500, "INTERNAL_ERROR"))
    
    return AgentHTTPException(
        status_code=status_code,
        message=exception.message,
        error_code=error_code,
        details=exception.details
    )
