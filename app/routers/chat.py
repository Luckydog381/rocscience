from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from app.deps import get_db
from app.services.session_service import SessionService
from app.services.agent_service import AgentService, get_agent_service
from app.schemas.chat import (
    ChatSession, 
    ChatRequest, 
    ChatResponse,
    ChatMessage as ChatMessageSchema,
    SessionWithMessages
)
import uuid
from datetime import datetime

router = APIRouter()

@router.post("/sessions", response_model=ChatSession, status_code=201)
def create_session(db: Session = Depends(get_db)):
    """
    Create a new chat session.
    """
    session_service = SessionService(db)
    return session_service.create_session()

@router.post("/sessions/{session_id}/chat", response_model=ChatResponse)
async def chat_in_session(
    session_id: str,
    request: ChatRequest,
    db: Session = Depends(get_db),
    agent_service: AgentService = Depends(get_agent_service)
):
    """
    Send a message in a specific session and get AI response.
    
    This endpoint:
    1. Validates the session exists
    2. Saves the user message
    3. Processes the query through the intelligent agent
    4. Saves the assistant response
    5. Records tool usage (none/calculation/rag)
    6. Stores RAG metadata if search_documents was used
    
    Returns the assistant's response with tool tracking information.
    """
    session_service = SessionService(db)
    
    # Verify session exists
    session = session_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    try:
        # Save user message (user messages don't have tool_used)
        user_message_id = str(uuid.uuid4())
        session_service.add_message(
            session_id=session_id,
            message_id=user_message_id,
            role="user",
            content=request.message,
            tool_used=None  # User messages have no tool usage
        )
        
        # Get chat history for context
        history = session_service.get_chat_history(session_id)
        
        # Process through agent
        agent_result = agent_service.process_chat(
            query=request.message,
            chat_history=history
        )
        
        # Determine tool used
        tools_used = agent_result.get("tools_used", [])
        tool_type = "none"
        
        if "search_documents" in tools_used:
            tool_type = "rag"
            
            # Store RAG results if available
            rag_results = agent_result.get("rag_results", [])
            if rag_results:
                for rag_item in rag_results:
                    session_service.add_retrieved_doc(
                        session_id=session_id,
                        doc_id=str(rag_item.get("id", "")),
                        content=rag_item.get("content", ""),
                        source=rag_item.get("source", ""),
                        confidence=rag_item.get("score", 0.0) / 100.0  # Convert percentage to decimal
                    )
        
        elif "calculate" in tools_used:
            tool_type = "calculation"
            
            # Store calculation in tool logs
            tool_executions = agent_result.get("tool_executions", [])
            for tool_exec in tool_executions:
                if tool_exec.get("tool_name") == "calculate":
                    session_service.add_tool_log(
                        session_id=session_id,
                        tool_name="calculate",
                        tool_input=str(tool_exec.get("tool_input", "")),
                        tool_output=tool_exec.get("tool_output", "")
                    )
        
        # Save assistant message with tool tracking
        assistant_message_id = str(uuid.uuid4())
        session_service.add_message(
            session_id=session_id,
            message_id=assistant_message_id,
            role="assistant",
            content=agent_result["response"],
            tool_used=tool_type  # Store which tool was used
        )
        
        # Prepare response
        return ChatResponse(
            session_id=session_id,
            response=agent_result["response"],
            tool_used=tool_type,
            rag_results=agent_result.get("rag_results"),
            tools_executed=agent_result.get("tool_executions")
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing chat: {str(e)}")

@router.get("/sessions/{session_id}", response_model=SessionWithMessages)
def get_session(session_id: str, db: Session = Depends(get_db)):
    """
    Get a specific chat session by its ID, including all messages, tool logs, and RAG results.
    """
    session_service = SessionService(db)
    session = session_service.get_session_with_details(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session

@router.get("/sessions", response_model=List[ChatSession])
def get_all_sessions(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Get a list of all chat sessions with basic info (no messages).
    """
    session_service = SessionService(db)
    return session_service.get_all_sessions(skip=skip, limit=limit)

@router.delete("/sessions/{session_id}", status_code=200)
def delete_session(session_id: str, db: Session = Depends(get_db)):
    """
    Delete a specific chat session by its ID.
    This will cascade delete all messages, tool logs, and retrieved docs.
    """
    session_service = SessionService(db)
    session = session_service.delete_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"message": f"Successfully deleted session '{session_id}'."}




