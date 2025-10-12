from sqlalchemy.orm import Session
from app.models.session import ChatSession
from app.schemas.chat import ChatSessionCreate
import uuid

def get_session(db: Session, session_id: str) -> ChatSession | None:
    return db.query(ChatSession).filter(ChatSession.id == session_id).first()

def create_session(db: Session, session: ChatSessionCreate) -> ChatSession:
    db_session = ChatSession(id=session.id)
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    return db_session

def get_all_sessions(db: Session, skip: int = 0, limit: int = 100):
    return db.query(ChatSession).offset(skip).limit(limit).all()

def delete_session(db: Session, session_id: str):
    db_session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if db_session:
        db.delete(db_session)
        db.commit()
    return db_session
