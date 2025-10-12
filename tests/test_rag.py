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

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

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
    engine.dispose() # Close all connections
    if os.path.exists("./test.db"):
        os.remove("./test.db")

def test_add_documents():
    collection_name = "test_collection_add"
    response = client.post(
        "/rag/documents/add",
        json={
            "documents": [
                {"page_content": "This is a test document.", "metadata": {"source": "test"}},
                {"page_content": "This is another test document.", "metadata": {"source": "test"}},
            ],
            "collection_name": collection_name,
        },
    )
    assert response.status_code == 201
    assert response.json() == {"message": f"Successfully added 2 documents to collection '{collection_name}'."}
    
    # Clean up
    client.post(f"/rag/collections/delete/{collection_name}")

def test_query_documents():
    collection_name = "test_collection_query"
    # Add a document first
    client.post(
        "/rag/documents/add",
        json={
            "documents": [
                {"page_content": "The sky is blue.", "metadata": {"topic": "nature"}},
            ],
            "collection_name": collection_name,
        },
    )

    response = client.post(
        "/rag/documents/query",
        json={"query": "What color is the sky?", "collection_name": collection_name},
    )
    assert response.status_code == 200
    assert "blue" in response.json()["result"]

    # Test with filter
    response = client.post(
        "/rag/documents/query",
        json={"query": "What color is the sky?", "collection_name": collection_name, "filters": {"topic": "nature"}},
    )
    assert response.status_code == 200
    assert "blue" in response.json()["result"]

    # Test with non-matching filter
    response = client.post(
        "/rag/documents/query",
        json={"query": "What color is the sky?", "collection_name": collection_name, "filters": {"topic": "space"}},
    )
    assert response.status_code == 200
    assert response.json()["result"] == "No results found."

    # Clean up
    client.post(f"/rag/collections/delete/{collection_name}")


def test_list_documents():
    collection_name = "test_collection_list"
    client.post(
        "/rag/documents/add",
        json={
            "documents": [
                {"page_content": "Doc 1", "metadata": {}},
                {"page_content": "Doc 2", "metadata": {}},
            ],
            "collection_name": collection_name,
        },
    )

    response = client.get(f"/rag/documents/list/{collection_name}")
    assert response.status_code == 200
    data = response.json()
    assert len(data["documents"]) >= 2 # Can be more if other tests left data
    
    # Clean up
    client.post(f"/rag/collections/delete/{collection_name}")

def test_delete_documents():
    collection_name = "test_collection_delete"
    add_response = client.post(
        "/rag/documents/add",
        json={
            "documents": [
                {"page_content": "To be deleted.", "metadata": {}},
            ],
            "collection_name": collection_name,
        },
    )
    assert add_response.status_code == 201
    
    # Get the document id
    list_response = client.get(f"/rag/documents/list/{collection_name}")
    docs = list_response.json()["documents"]
    assert len(docs) > 0
    doc_id = docs[0]["id"]

    delete_response = client.post(
        "/rag/documents/delete",
        json={"document_ids": [doc_id], "collection_name": collection_name},
    )
    assert delete_response.status_code == 200
    assert delete_response.json() == {"message": f"Successfully deleted 1 documents from collection '{collection_name}'."}

    # Verify it's deleted
    list_response_after_delete = client.get(f"/rag/documents/list/{collection_name}")
    # This check is tricky because of async nature of deletion. A small delay might be needed in a real-world scenario.
    # For now, we hope for the best.
    docs_after_delete = [d for d in list_response_after_delete.json()["documents"] if d["id"] == doc_id]
    assert len(docs_after_delete) == 0

    # Clean up
    client.post(f"/rag/collections/delete/{collection_name}")

def test_delete_collection():
    collection_name = "test_collection_delete_whole"
    client.post(
        "/rag/documents/add",
        json={
            "documents": [{"page_content": "some content", "metadata": {}}],
            "collection_name": collection_name,
        },
    )

    delete_response = client.post(f"/rag/collections/delete/{collection_name}")
    assert delete_response.status_code == 200
    assert delete_response.json() == {"message": f"Successfully deleted collection '{collection_name}'."}

    # Verify collection is gone
    # This might fail if the collection is recreated automatically on list
    try:
        list_response = client.get(f"/rag/documents/list/{collection_name}")
        # If the collection is recreated, it should be empty
        assert len(list_response.json()["documents"]) == 0
    except Exception as e:
        # If qdrant truly deleted it, we might get an error.
        # This is a bit of a weak assertion.
        assert "not found" in str(e).lower()

def test_ingest_bulk_documents():
    collection_name = "documents" # The service defaults to this
    
    # Ensure the collection is clean before test
    client.post(f"/rag/collections/delete/{collection_name}")

    ingest_data = {
        "documents": [
            {
                "link": "https://www.rocscience.com/help/settle3/documentation/soil-profiles/rslog-import",
                "content": "This document is about RSLog import in Settle3."
            },
            {
                "link": "https://www.rocscience.com/help/slide2/documentation/materials/anisotropic-strength",
                "content": "This document explains anisotropic strength in Slide2."
            }
        ]
    }
    
    response = client.post("/rag/documents/ingest-bulk", json=ingest_data)
    assert response.status_code == 201
    assert response.json() == {"message": "Successfully ingested 2 documents."}

    # Verify the documents were added with correct metadata by querying
    
    # Query for Settle3 doc
    query_response_settle3 = client.post(
        "/rag/documents/query",
        json={
            "query": "What is RSLog import?",
            "collection_name": collection_name,
            "filters": {"category": "settle3"}
        }
    )
    assert query_response_settle3.status_code == 200
    assert "RSLog import in Settle3" in query_response_settle3.json()["result"]

    # Query for Slide2 doc with a more specific filter
    query_response_slide2 = client.post(
        "/rag/documents/query",
        json={
            "query": "anisotropic strength",
            "collection_name": collection_name,
            "filters": {"filter_id": "documentation/materials/anisotropic-strength"}
        }
    )
    assert query_response_slide2.status_code == 200
    assert "anisotropic strength in Slide2" in query_response_slide2.json()["result"]

    # Clean up
    client.post(f"/rag/collections/delete/{collection_name}")


