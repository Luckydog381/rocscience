import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.deps import get_db
from app.models.base import Base
import os
from dotenv import load_dotenv

load_dotenv()

SQLALCHEMY_DATABASE_URL = "sqlite:///./test_chat.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_and_teardown_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_create_session():
    response = client.post("/chat/sessions")
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert "created_at" in data
    assert data["messages"] == []
    assert data["tools_used"] == []
    assert data["retrieved_docs"] == []

def test_get_session():
    # First, create a session
    create_response = client.post("/chat/sessions")
    session_id = create_response.json()["id"]

    # Now, get the session
    get_response = client.get(f"/chat/sessions/{session_id}")
    assert get_response.status_code == 200
    data = get_response.json()
    assert data["id"] == session_id

def test_get_session_not_found():
    response = client.get("/chat/sessions/non_existent_id")
    assert response.status_code == 404

def test_get_all_sessions():
    # Clear the table for a clean test
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    # Create a couple of sessions
    client.post("/chat/sessions")
    client.post("/chat/sessions")

    response = client.get("/chat/sessions")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 2

def test_delete_session():
    # Create a session to delete
    create_response = client.post("/chat/sessions")
    session_id = create_response.json()["id"]

    # Delete the session
    delete_response = client.delete(f"/chat/sessions/{session_id}")
    assert delete_response.status_code == 200
    assert delete_response.json() == {"message": f"Successfully deleted session '{session_id}'."}

    # Verify it's deleted
    get_response = client.get(f"/chat/sessions/{session_id}")
    assert get_response.status_code == 404

def test_delete_session_not_found():
    response = client.delete("/chat/sessions/non_existent_id")
    assert response.status_code == 404

def test_handle_chat_new_session():
    response = client.post("/chat/chat", json={"message": "Hello"})
    assert response.status_code == 200
    data = response.json()
    assert "session_id" in data
    assert "response" in data
    assert "Received message: 'Hello'" in data["response"]

def test_handle_chat_existing_session():
    create_response = client.post("/chat/sessions")
    session_id = create_response.json()["id"]

    response = client.post("/chat/chat", json={"session_id": session_id, "message": "Hello again"})
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == session_id
    assert f"Received message: 'Hello again' in session '{session_id}'" in data["response"]


