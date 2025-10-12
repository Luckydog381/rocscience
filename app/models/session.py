from sqlalchemy import Column, String, DateTime
from sqlalchemy.orm import relationship
from app.models.base import Base
import datetime

# Import related models to ensure they are registered with the Base
from app.models.message import Message
from app.models.tool_log import ToolLog
from app.models.retrieved_doc import RetrievedDoc

class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(String, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    messages = relationship("Message", back_populates="session", cascade="all, delete-orphan")
    tool_logs = relationship("ToolLog", back_populates="session", cascade="all, delete-orphan")
    retrieved_docs = relationship("RetrievedDoc", back_populates="session", cascade="all, delete-orphan")


