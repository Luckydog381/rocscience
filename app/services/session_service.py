from sqlalchemy.orm import Session
from app.crud import session as crud_session
from app.schemas.chat import ChatSessionCreate, ChatSession as ChatSessionSchema, SessionWithMessages
from app.models.message import Message
from app.models.tool_log import ToolLog
from app.models.retrieved_doc import RetrievedDoc
from datetime import datetime
import uuid

class SessionService:
    def __init__(self, db: Session):
        self.db = db

    def create_session(self) -> ChatSessionSchema:
        session_create = ChatSessionCreate()
        session = crud_session.create_session(self.db, session_create)
        return ChatSessionSchema.from_orm(session)

    def get_session(self, session_id: str) -> ChatSessionSchema | None:
        session = crud_session.get_session(self.db, session_id)
        if session:
            return ChatSessionSchema.from_orm(session)
        return None
    
    def get_session_with_details(self, session_id: str) -> SessionWithMessages | None:
        """Get session with all messages, tool logs, and retrieved docs"""
        session = crud_session.get_session(self.db, session_id)
        if session:
            return SessionWithMessages.from_orm(session)
        return None

    def get_all_sessions(self, skip: int = 0, limit: int = 100) -> list[ChatSessionSchema]:
        sessions = crud_session.get_all_sessions(self.db, skip, limit)
        return [ChatSessionSchema.from_orm(s) for s in sessions]

    def delete_session(self, session_id: str):
        return crud_session.delete_session(self.db, session_id)
    
    def add_message(self, session_id: str, message_id: str, role: str, content: str, tool_used: str = None):
        """Add a message to a session"""
        message = Message(
            id=message_id,
            session_id=session_id,
            role=role,
            content=content,
            timestamp=datetime.utcnow(),
            tool_used=tool_used  # Store which tool was used (if any)
        )
        self.db.add(message)
        self.db.commit()
        return message
    
    def add_tool_log(self, session_id: str, tool_name: str, tool_input: str, tool_output: str):
        """Add a tool execution log to a session"""
        tool_log = ToolLog(
            id=str(uuid.uuid4()),
            session_id=session_id,
            tool_name=tool_name,
            input=tool_input,
            output=tool_output,
            timestamp=datetime.utcnow()
        )
        self.db.add(tool_log)
        self.db.commit()
        return tool_log
    
    def add_retrieved_doc(self, session_id: str, doc_id: str, content: str, source: str, confidence: float):
        """Add a retrieved document to a session"""
        retrieved_doc = RetrievedDoc(
            id=str(uuid.uuid4()),
            session_id=session_id,
            doc_id=doc_id,
            snippet=content,  # Using snippet field for content
            source=source,    # Store the source URL/link
            confidence=confidence
        )
        self.db.add(retrieved_doc)
        self.db.commit()
        return retrieved_doc
    
    def get_chat_history(self, session_id: str) -> list[dict]:
        """Get chat history in format expected by agent"""
        messages = self.db.query(Message).filter(
            Message.session_id == session_id
        ).order_by(Message.timestamp).all()
        
        return [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]


