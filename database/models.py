"""
Database models for production session storage
"""
import uuid
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from sqlalchemy import (
    create_engine, 
    Column, 
    String, 
    Text, 
    DateTime, 
    Integer, 
    Boolean,
    JSON,
    ForeignKey,
    Index
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from sqlalchemy.dialects.postgresql import UUID
from pydantic import BaseModel

from config.production_settings import production_settings

Base = declarative_base()


class SessionModel(Base):
    """Database model for conversation sessions"""
    __tablename__ = "sessions"
    
    session_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(255), nullable=True, index=True)
    status = Column(String(20), default="active", index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=True, index=True)
    metadata = Column(JSON, default=dict)
    
    # Relationships
    messages = relationship("MessageModel", back_populates="session", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_user_status', 'user_id', 'status'),
        Index('idx_expires_at', 'expires_at'),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "status": self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "expires_at": self.expires_at,
            "metadata": self.metadata or {}
        }


class MessageModel(Base):
    """Database model for chat messages"""
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("sessions.session_id"), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    metadata = Column(JSON, default=dict)
    tool_calls = Column(JSON, nullable=True)
    tool_call_id = Column(String(255), nullable=True)
    
    # Relationships
    session = relationship("SessionModel", back_populates="messages")
    
    # Indexes
    __table_args__ = (
        Index('idx_session_timestamp', 'session_id', 'timestamp'),
        Index('idx_role', 'role'),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "session_id": self.session_id,
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp,
            "metadata": self.metadata or {},
            "tool_calls": self.tool_calls,
            "tool_call_id": self.tool_call_id
        }


class ToolCallModel(Base):
    """Database model for tool call logs"""
    __tablename__ = "tool_calls"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), nullable=False, index=True)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=True)
    tool_name = Column(String(100), nullable=False, index=True)
    arguments = Column(JSON, nullable=False)
    result = Column(JSON, nullable=True)
    status = Column(String(20), nullable=False, index=True)
    error_message = Column(Text, nullable=True)
    execution_time_ms = Column(Integer, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Indexes
    __table_args__ = (
        Index('idx_tool_timestamp', 'tool_name', 'timestamp'),
        Index('idx_session_tool', 'session_id', 'tool_name'),
    )


class UserModel(Base):
    """Database model for users (optional)"""
    __tablename__ = "users"
    
    user_id = Column(String(255), primary_key=True)
    email = Column(String(255), unique=True, nullable=True, index=True)
    name = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    metadata = Column(JSON, default=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "user_id": self.user_id,
            "email": self.email,
            "name": self.name,
            "is_active": self.is_active,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "metadata": self.metadata or {}
        }


class DatabaseManager:
    """Database management and operations"""
    
    def __init__(self, database_url: Optional[str] = None):
        self.database_url = database_url or production_settings.database.url
        self.engine = create_engine(
            self.database_url,
            pool_size=production_settings.database.pool_size,
            max_overflow=production_settings.database.max_overflow,
            pool_timeout=production_settings.database.pool_timeout,
            pool_recycle=production_settings.database.pool_recycle,
            echo=production_settings.database.echo
        )
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
    
    def create_tables(self):
        """Create all database tables"""
        Base.metadata.create_all(bind=self.engine)
    
    def drop_tables(self):
        """Drop all database tables"""
        Base.metadata.drop_all(bind=self.engine)
    
    def get_session(self) -> Session:
        """Get database session"""
        return self.SessionLocal()
    
    def health_check(self) -> Dict[str, Any]:
        """Check database health"""
        try:
            with self.get_session() as db:
                # Simple query to test connection
                result = db.execute("SELECT 1").fetchone()
                return {
                    "status": "healthy",
                    "database": "connected",
                    "result": result[0] if result else None
                }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }


class SessionRepository:
    """Repository for session operations"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    def create_session(self, user_id: Optional[str] = None, expires_hours: int = 24) -> SessionModel:
        """Create a new session"""
        with self.db_manager.get_session() as db:
            session = SessionModel(
                user_id=user_id,
                expires_at=datetime.utcnow() + timedelta(hours=expires_hours)
            )
            db.add(session)
            db.commit()
            db.refresh(session)
            return session
    
    def get_session(self, session_id: str) -> Optional[SessionModel]:
        """Get session by ID"""
        with self.db_manager.get_session() as db:
            return db.query(SessionModel).filter(SessionModel.session_id == session_id).first()
    
    def update_session(self, session_id: str, **kwargs) -> bool:
        """Update session"""
        with self.db_manager.get_session() as db:
            session = db.query(SessionModel).filter(SessionModel.session_id == session_id).first()
            if session:
                for key, value in kwargs.items():
                    setattr(session, key, value)
                session.updated_at = datetime.utcnow()
                db.commit()
                return True
            return False
    
    def delete_session(self, session_id: str) -> bool:
        """Delete session"""
        with self.db_manager.get_session() as db:
            session = db.query(SessionModel).filter(SessionModel.session_id == session_id).first()
            if session:
                db.delete(session)
                db.commit()
                return True
            return False
    
    def get_user_sessions(self, user_id: str, active_only: bool = True) -> List[SessionModel]:
        """Get all sessions for a user"""
        with self.db_manager.get_session() as db:
            query = db.query(SessionModel).filter(SessionModel.user_id == user_id)
            if active_only:
                query = query.filter(SessionModel.status == "active")
            return query.order_by(SessionModel.updated_at.desc()).all()
    
    def cleanup_expired_sessions(self) -> int:
        """Clean up expired sessions"""
        with self.db_manager.get_session() as db:
            count = db.query(SessionModel).filter(
                SessionModel.expires_at < datetime.utcnow()
            ).count()
            
            db.query(SessionModel).filter(
                SessionModel.expires_at < datetime.utcnow()
            ).delete()
            
            db.commit()
            return count


class MessageRepository:
    """Repository for message operations"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    def add_message(
        self, 
        session_id: str, 
        role: str, 
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
        tool_calls: Optional[List[Dict[str, Any]]] = None,
        tool_call_id: Optional[str] = None
    ) -> MessageModel:
        """Add message to session"""
        with self.db_manager.get_session() as db:
            message = MessageModel(
                session_id=session_id,
                role=role,
                content=content,
                metadata=metadata or {},
                tool_calls=tool_calls,
                tool_call_id=tool_call_id
            )
            db.add(message)
            db.commit()
            db.refresh(message)
            return message
    
    def get_session_messages(
        self, 
        session_id: str, 
        limit: Optional[int] = None,
        offset: int = 0
    ) -> List[MessageModel]:
        """Get messages for a session"""
        with self.db_manager.get_session() as db:
            query = db.query(MessageModel).filter(
                MessageModel.session_id == session_id
            ).order_by(MessageModel.timestamp.asc())
            
            if offset:
                query = query.offset(offset)
            
            if limit:
                query = query.limit(limit)
            
            return query.all()
    
    def get_message_count(self, session_id: str) -> int:
        """Get message count for session"""
        with self.db_manager.get_session() as db:
            return db.query(MessageModel).filter(
                MessageModel.session_id == session_id
            ).count()


class ToolCallRepository:
    """Repository for tool call logging"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    def log_tool_call(
        self,
        session_id: str,
        tool_name: str,
        arguments: Dict[str, Any],
        result: Optional[Dict[str, Any]] = None,
        status: str = "success",
        error_message: Optional[str] = None,
        execution_time_ms: Optional[int] = None,
        message_id: Optional[int] = None
    ) -> ToolCallModel:
        """Log a tool call"""
        with self.db_manager.get_session() as db:
            tool_call = ToolCallModel(
                session_id=session_id,
                message_id=message_id,
                tool_name=tool_name,
                arguments=arguments,
                result=result,
                status=status,
                error_message=error_message,
                execution_time_ms=execution_time_ms
            )
            db.add(tool_call)
            db.commit()
            db.refresh(tool_call)
            return tool_call
    
    def get_tool_usage_stats(self, days: int = 30) -> List[Dict[str, Any]]:
        """Get tool usage statistics"""
        with self.db_manager.get_session() as db:
            from sqlalchemy import func
            
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            result = db.query(
                ToolCallModel.tool_name,
                func.count(ToolCallModel.id).label('call_count'),
                func.avg(ToolCallModel.execution_time_ms).label('avg_execution_time'),
                func.sum(func.case(
                    (ToolCallModel.status == 'success', 1),
                    else_=0
                )).label('success_count'),
                func.sum(func.case(
                    (ToolCallModel.status == 'error', 1),
                    else_=0
                )).label('error_count')
            ).filter(
                ToolCallModel.timestamp >= cutoff_date
            ).group_by(
                ToolCallModel.tool_name
            ).all()
            
            return [
                {
                    "tool_name": row.tool_name,
                    "call_count": row.call_count,
                    "avg_execution_time_ms": float(row.avg_execution_time) if row.avg_execution_time else 0,
                    "success_count": row.success_count,
                    "error_count": row.error_count,
                    "success_rate": row.success_count / row.call_count if row.call_count > 0 else 0
                }
                for row in result
            ]


# Global database manager instance
db_manager = DatabaseManager()

# Create tables on import (for development)
if production_settings.environment == "development":
    try:
        db_manager.create_tables()
    except Exception:
        pass  # Ignore errors during development
