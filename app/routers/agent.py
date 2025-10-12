from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.deps import get_db
from app.services.agent_service import AgentService, get_agent_service
from pydantic import BaseModel
from typing import List, Optional, Dict, Any

router = APIRouter()

class ChatMessage(BaseModel):
    role: str
    content: str

class ToolExecution(BaseModel):
    tool_name: str
    tool_input: Dict[str, Any]
    tool_output: str
    execution_order: int

class AgentChatRequest(BaseModel):
    query: str
    chat_history: Optional[List[ChatMessage]] = None

class AgentChatResponse(BaseModel):
    response: str
    tools_used: List[str]
    tool_executions: Optional[List[ToolExecution]] = None
    thinking_process: Optional[str] = None
    type: str

@router.post("/chat", response_model=AgentChatResponse)
async def agent_chat(
    request: AgentChatRequest,
    agent_service: AgentService = Depends(get_agent_service)
):
    """
    Intelligent chat endpoint that automatically decides which tool to use:
    - RAG for document search
    - Calculator for math
    - Clarification when needed  
    - General knowledge for other queries
    
    Returns detailed information about tool usage and decision process.
    """
    try:
        # Convert chat history to dict format
        history = None
        if request.chat_history:
            history = [
                {"role": msg.role, "content": msg.content} 
                for msg in request.chat_history
            ]
        
        result = agent_service.process_chat(
            query=request.query,
            chat_history=history
        )
        
        return AgentChatResponse(**result)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

