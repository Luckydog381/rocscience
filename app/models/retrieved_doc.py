from sqlalchemy import Column, String, Float, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import Base

class RetrievedDoc(Base):
    __tablename__ = "retrieved_docs"

    id = Column(String, primary_key=True, index=True)
    session_id = Column(String, ForeignKey("chat_sessions.id"))
    doc_id = Column(String)
    snippet = Column(Text)  # Content/snippet from the document
    source = Column(String)  # Source link/URL
    confidence = Column(Float)

    session = relationship("ChatSession", back_populates="retrieved_docs")


