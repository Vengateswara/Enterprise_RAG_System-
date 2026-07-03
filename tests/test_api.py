# tests/test_api.py
import pytest
from fastapi.testclient import TestClient
from app.main import app
import os

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert "status" in response.json()

def test_upload_document():
    # Create a test file
    test_file = "test.txt"
    with open(test_file, "w") as f:
        f.write("Test content for document upload")
    
    with open(test_file, "rb") as f:
        response = client.post(
            "/api/v1/upload",
            files={"file": ("test.txt", f, "text/plain")}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["filename"] == "test.txt"
    assert "document_id" in data
    
    # Cleanup
    os.remove(test_file)

def test_query():
    # First upload a document
    test_content = "This is a test document about enterprise AI systems."
    with open("test.txt", "w") as f:
        f.write(test_content)
    
    with open("test.txt", "rb") as f:
        upload_response = client.post(
            "/api/v1/upload",
            files={"file": ("test.txt", f, "text/plain")}
        )
    
    assert upload_response.status_code == 200
    
    # Test query
    query_response = client.post(
        "/api/v1/query",
        json={"question": "What is this document about?"}
    )
    
    assert query_response.status_code == 200
    data = query_response.json()
    assert "answer" in data
    assert "sources" in data
    
    # Cleanup
    os.remove("test.txt")

# tests/test_services.py
import pytest
from app.services.embedding_service import EmbeddingService
from app.services.text_splitter_service import TextSplitterService
from app.services.vector_store_service import VectorStoreService

def test_embedding_service():
    service = EmbeddingService()
    text = "This is a test sentence."
    embedding = service.embed_text(text)
    assert len(embedding) == service.get_embedding_dimension()

def test_text_splitter():
    service = TextSplitterService()
    text = "This is a test document.\n\nIt has multiple paragraphs."
    # Test recursive splitting
    chunks = service.recursive_splitter.split_text(text)
    assert len(chunks) > 0