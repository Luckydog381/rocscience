"""
Enhanced AI Agent API endpoints with proper session management and error handling
"""
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from typing import Optional, List, Dict, Any
import logging
from datetime import datetime

from ai_agent_enhanced import EnhancedAIAgent
from core.dependencies import get_service
from core.exceptions import (
    BaseAgentException, 
    SessionNotFoundError, 
    ValidationError,
    map_exception_to_http
)
from core.response_models import (
    APIResponse,
    ChatResponse, 
    SessionInfo,
    SessionHistoryResponse,
    SessionListResponse,
    ChatMessageResponse,
    PaginationInfo,
    success_response,
    error_response
)
from core.session_manager import get_session_manager
from .schemas.agent_schemas import (
    ChatRequest,
    CreateSessionRequest,
    SessionHistoryRequest,
    ListSessionsRequest
)

logger = logging.getLogger(__name__)

router = APIRouter()


# Global singleton instance of EnhancedAIAgent
agent_instance = None

# Dependency injection
def get_ai_agent() -> EnhancedAIAgent:
    """Get the global AI Agent instance"""
    global agent_instance
    if agent_instance is None:
        agent_instance = EnhancedAIAgent()
    return agent_instance


@router.post("/chat", response_model=APIResponse[ChatResponse])
async def chat(
    request: ChatRequest,
    agent: EnhancedAIAgent = Depends(get_ai_agent)
) -> APIResponse[ChatResponse]:
    """
    Send a message to the AI agent
    
    Creates a new session if session_id is not provided.
    Supports tool calling and RAG integration.
    """
    try:
        # Create session if not provided
        session_id = request.session_id
        if not session_id:
            session_id = await agent.create_session()
            logger.info(f"Created new session for chat: {session_id}")
        
        # Process the message
        result = await agent.process_message(
            session_id=session_id,
            message=request.message,
            include_rag=request.include_rag,
            max_tool_calls=request.max_tool_calls
        )
        
        # Convert DetailedToolCall objects to dict format for the response
        if "tool_calls_detailed" in result:
            detailed_tool_calls = []
            for tool_call in result["tool_calls_detailed"]:
                if hasattr(tool_call, 'dict'):
                    detailed_tool_calls.append(tool_call.dict())
                else:
                    detailed_tool_calls.append(tool_call)
            result["tool_calls_detailed"] = detailed_tool_calls
            
        chat_response = ChatResponse(**result)
        
        return success_response(
            data=chat_response,
            message="Message processed successfully"
        )
        
    except BaseAgentException as e:
        logger.error(f"Agent error in chat: {e}")
        raise map_exception_to_http(e)
    except Exception as e:
        logger.error(f"Unexpected error in chat: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/create-sessions", response_model=APIResponse[SessionInfo])
async def create_session(
    request: CreateSessionRequest = CreateSessionRequest(),
    agent: EnhancedAIAgent = Depends(get_ai_agent)
) -> APIResponse[SessionInfo]:
    """Create a new conversation session"""
    try:
        session_id = await agent.create_session(user_id=request.user_id)
        
        session_manager = get_session_manager()
        session = session_manager.get_session(session_id)
        
        session_info = SessionInfo(
            session_id=session_id,
            created_at=session.created_at,
            message_count=len(session.messages),
            status=session.status.value
        )
        
        return success_response(
            data=session_info,
            message="Session created successfully"
        )
        
    except Exception as e:
        logger.error(f"Error creating session: {e}")
        raise HTTPException(status_code=500, detail="Failed to create session")


@router.get("/sessions/{session_id}/history", response_model=APIResponse[SessionHistoryResponse])
async def get_session_history(
    session_id: str,
    limit: Optional[int] = None,
    agent: EnhancedAIAgent = Depends(get_ai_agent)
) -> APIResponse[SessionHistoryResponse]:
    """Get conversation history for a session"""
    try:
        history = agent.get_session_history(session_id, limit=limit)
        
        messages = [
            ChatMessageResponse(
                role=msg["role"],
                content=msg["content"],
                timestamp=datetime.fromisoformat(msg["timestamp"]),
                metadata=msg.get("metadata")
            )
            for msg in history
        ]
        
        history_response = SessionHistoryResponse(
            session_id=session_id,
            messages=messages,
            total_messages=len(messages)
        )
        
        return success_response(
            data=history_response,
            message="Session history retrieved successfully"
        )
        
    except SessionNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting session history: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve session history")


@router.get("/sessions/{session_id}/info", response_model=APIResponse[SessionInfo])
async def get_session_info(session_id: str) -> APIResponse[SessionInfo]:
    """Get basic information about a session"""
    try:
        session_manager = get_session_manager()
        session = session_manager.get_session(session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session_info = SessionInfo(
            session_id=session_id,
            created_at=session.created_at,
            message_count=len(session.messages),
            status=session.status.value
        )
        
        return success_response(
            data=session_info,
            message="Session information retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Error getting session info: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve session information")
    

@router.get("/list-sessions", response_model=APIResponse[SessionListResponse])
async def list_sessions(
    user_id: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
    status: Optional[str] = None
) -> APIResponse[SessionListResponse]:
    """List all chat sessions with optional filtering"""
    try:
        session_manager = get_session_manager()
        
        # Get all sessions (this would ideally be paginated at the database level)
        all_sessions = session_manager.list_sessions()
        
        # Apply filters
        filtered_sessions = all_sessions
        
        if user_id:
            filtered_sessions = [s for s in filtered_sessions if s.user_id == user_id]
        
        if status:
            filtered_sessions = [s for s in filtered_sessions if s.status.value == status]
        
        # Calculate pagination
        total_sessions = len(filtered_sessions)
        total_pages = (total_sessions + limit - 1) // limit if limit > 0 else 1
        current_page = (offset // limit) + 1 if limit > 0 else 1
        has_next = offset + limit < total_sessions
        has_previous = offset > 0
        
        # Apply pagination
        paginated_sessions = filtered_sessions[offset:offset + limit] if limit > 0 else filtered_sessions
        
        # Convert to SessionInfo objects
        session_infos = []
        for session in paginated_sessions:
            session_info = SessionInfo(
                session_id=session.session_id,
                created_at=session.created_at,
                message_count=len(session.messages),
                status=session.status.value
            )
            session_infos.append(session_info)
        
        # Create pagination info
        pagination = PaginationInfo(
            page=current_page,
            page_size=limit,
            total_items=total_sessions,
            total_pages=total_pages,
            has_next=has_next,
            has_previous=has_previous
        )
        
        # Create response
        session_list_response = SessionListResponse(
            sessions=session_infos,
            total_sessions=total_sessions,
            pagination=pagination
        )
        
        return success_response(
            data=session_list_response,
            message=f"Retrieved {len(session_infos)} sessions successfully"
        )
        
    except Exception as e:
        logger.error(f"Error listing sessions: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve sessions")


@router.delete("/delete-sessions/{session_id}", response_model=APIResponse[Dict[str, bool]])
async def delete_session(
    session_id: str,
    agent: EnhancedAIAgent = Depends(get_ai_agent)
) -> APIResponse[Dict[str, bool]]:
    """Delete a conversation session"""
    try:
        deleted = agent.delete_session(session_id)
        
        if deleted:
            return success_response(
                data={"deleted": True},
                message="Session deleted successfully"
            )
        else:
            return success_response(
                data={"deleted": False},
                message="Session not found or already deleted"
            )
        
    except Exception as e:
        logger.error(f"Error deleting session: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete session")
    

@router.post("/sessions/cleanup")
async def cleanup_expired_sessions(background_tasks: BackgroundTasks) -> APIResponse[Dict[str, int]]:
    """Clean up expired sessions (admin endpoint)"""
    try:
        session_manager = get_session_manager()
        
        # Run cleanup in background
        def cleanup():
            expired_count = session_manager.cleanup_expired_sessions()
            logger.info(f"Cleaned up {expired_count} expired sessions")
            return expired_count
        
        background_tasks.add_task(cleanup)
        
        return success_response(
            data={"cleanup_started": True},
            message="Session cleanup started in background"
        )
        
    except Exception as e:
        logger.error(f"Error starting session cleanup: {e}")
        raise HTTPException(status_code=500, detail="Failed to start session cleanup")


@router.get("/tools", response_model=APIResponse[List[Dict[str, Any]]])
async def list_available_tools(agent: EnhancedAIAgent = Depends(get_ai_agent)) -> APIResponse[List[Dict[str, Any]]]:
    """List all available tools"""
    try:
        tools = agent.tool_registry.list_tools()
        
        tool_info = []
        for tool in tools:
            tool_info.append({
                "name": tool.name,
                "description": tool.description,
                "category": tool.category,
                "parameters": [
                    {
                        "name": p.name,
                        "type": p.type,
                        "description": p.description,
                        "required": p.required,
                        "default": p.default
                    }
                    for p in tool.parameters
                ]
            })
        
        return success_response(
            data=tool_info,
            message="Available tools retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Error listing tools: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve tools")


@router.get("/health")
async def agent_health() -> APIResponse[Dict[str, Any]]:
    """Health check for AI Agent service"""
    try:
        # Test agent initialization
        agent = EnhancedAIAgent()
        
        # Test tool registry
        tools_count = len(agent.tool_registry.list_tools())
        
        # Test session manager
        session_manager = get_session_manager()
        
        health_data = {
            "agent": "healthy",
            "tools_available": tools_count,
            "session_manager": "healthy",
            "timestamp": datetime.utcnow().isoformat()
        }
        
        return success_response(
            data=health_data,
            message="AI Agent is healthy"
        )
        
    except Exception as e:
        logger.error(f"AI Agent health check failed: {e}")
        raise HTTPException(status_code=503, detail="AI Agent service unhealthy")
