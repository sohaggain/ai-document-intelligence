"""Integration tests for the document API endpoints.

conftest.py points DATABASE_URL at a file-based SQLite database before any
`src` module is imported, so the app's own engine (used both by the request
dependency and by the startup lifespan) is already a test database — no
dependency override or dual-engine mismatch required. Tables are dropped and
recreated before each test for isolation. The OCR/AI layers are mocked so
tests run without Tesseract or a live Anthropic API key.
"""

import io
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from src.main import app
from src.database import Base, engine
from src.schemas import DocumentExtractionSchema


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as test_client:
        yield test_client


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_upload_rejects_unsupported_file_type(client):
    response = client.post(
        "/documents/upload",
        files={"file": ("archive.zip", io.BytesIO(b"dummy"), "application/zip")},
    )
    assert response.status_code == 415


@patch("src.api.routes.DocumentAIExtractor")
@patch("src.api.routes.extract_text")
def test_upload_success_flow(mock_extract_text, mock_extractor_cls, client):
    mock_extract_text.return_value = ("Invoice #123 Total: $50.00", "native_pdf")

    mock_extractor_instance = mock_extractor_cls.return_value
    mock_extractor_instance.extract.return_value = (
        DocumentExtractionSchema(document_type="invoice", document_number="123", total_amount=50.0),
        {"input_tokens": 100, "output_tokens": 50, "model": "claude-sonnet-4-6"},
    )

    response = client.post(
        "/documents/upload",
        files={"file": ("invoice.pdf", io.BytesIO(b"%PDF-1.4 fake"), "application/pdf")},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "completed"
    assert body["structured_data"]["total_amount"] == 50.0


def test_get_nonexistent_document_returns_404(client):
    response = client.get("/documents/does-not-exist")
    assert response.status_code == 404


def test_list_documents_returns_empty_list_initially(client):
    response = client.get("/documents")
    assert response.status_code == 200
    assert response.json() == []
