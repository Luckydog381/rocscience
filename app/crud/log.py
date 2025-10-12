from sqlalchemy.orm import Session
import uuid
from app.models import session, message, tool_log, retrieved_doc
from app.schemas import chat as chat_schema

# Session CRUD
def create_session(db: Session):
    session_id = str(uuid.uuid4())
    db_session = session.ChatSession(id=session_id)
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    return db_session

def get_session(db: Session, session_id: str):
    return db.query(session.ChatSession).filter(session.ChatSession.id == session_id).first()

# Message CRUD
def create_message(db: Session, message_data: chat_schema.Message, session_id: str):
    db_message = message.Message(
        id=str(uuid.uuid4()),
        session_id=session_id,
        role=message_data.role,
        content=message_data.content,
        timestamp=message_data.timestamp
    )
    db.add(db_message)
    db.commit()
    db.refresh(db_message)
    return db_message

# ToolLog CRUD
def create_tool_log(db: Session, tool_log_data: chat_schema.ToolLog, session_id: str):
    db_tool_log = tool_log.ToolLog(
        id=str(uuid.uuid4()),
        session_id=session_id,
        tool_name=tool_log_data.tool_name,
        input=tool_log_data.input,
        output=tool_log_data.output,
        timestamp=tool_log_data.timestamp
    )
    db.add(db_tool_log)
    db.commit()
    db.refresh(db_tool_log)
    return db_tool_log

# RetrievedDoc CRUD
def create_retrieved_doc(db: Session, retrieved_doc_data: chat_schema.RetrievedDoc, session_id: str):
    db_retrieved_doc = retrieved_doc.RetrievedDoc(
        id=str(uuid.uuid4()),
        session_id=session_id,
        doc_id=retrieved_doc_data.doc_id,
        snippet=retrieved_doc_data.snippet,
        confidence=retrieved_doc_data.confidence
    )
    db.add(db_retrieved_doc)
    db.commit()
    db.refresh(db_retrieved_doc)
    return db_retrieved_doc
