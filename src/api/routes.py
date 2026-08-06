"""API endpoints for the document intelligence pipeline."""

import hashlib
import uuid
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session
from sqlalchemy import select

from src.config import get_settings
from src.database import get_db
from src.models import Document, ExtractedData
from src.schemas import DocumentResponse, DocumentListItem
from src.ocr.extractor import extract_text, OCRExtractionError
from src.ai.document_ai import DocumentAIExtractor, ExtractionError
from src.utils.logger import get_logger

settings = get_settings()
logger = get_logger(__name__, settings.log_level)
router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_CONTENT_TYPES = {"application/pdf", "image/png", "image/jpeg", "image/jpg", "image/webp"}


def _get_extractor() -> DocumentAIExtractor:
    # Instantiated per-request rather than at import time so tests can
    # monkeypatch settings.anthropic_api_key before the client is built.
    return DocumentAIExtractor()


@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Upload a PDF or image, run OCR + AI extraction, and persist the result."""
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported content type '{file.content_type}'. "
            f"Allowed: {sorted(ALLOWED_CONTENT_TYPES)}",
        )

    file_bytes = await file.read()

    if len(file_bytes) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds max upload size of {settings.max_upload_size_mb}MB.",
        )

    file_hash = hashlib.sha256(file_bytes).hexdigest()

    # Idempotency: if we've already processed this exact file, return the existing record.
    existing = db.execute(select(Document).where(Document.file_hash == file_hash)).scalar_one_or_none()
    if existing:
        logger.info("duplicate_upload_detected", extra={"document_id": existing.id})
        return _to_response(existing)

    document = Document(
        id=str(uuid.uuid4()),
        filename=file.filename or "unknown",
        content_type=file.content_type,
        file_hash=file_hash,
        file_size_bytes=len(file_bytes),
        ocr_method="pending",
        status="processing",
    )

    # Persist the file to disk for auditability (referenced by hash, not trusted for path traversal).
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    (upload_dir / f"{file_hash}").write_bytes(file_bytes)

    try:
        raw_text, ocr_method = extract_text(file_bytes, file.content_type)
        document.raw_text = raw_text
        document.ocr_method = ocr_method
    except OCRExtractionError as exc:
        document.status = "failed"
        document.error_message = f"OCR failed: {exc}"
        document.ocr_method = "failed"
        db.add(document)
        db.commit()
        db.refresh(document)
        logger.error("ocr_failed", extra={"document_id": document.id, "error": str(exc)})
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    db.add(document)
    db.commit()
    db.refresh(document)

    try:
        extractor = _get_extractor()
        validated_data, usage = extractor.extract(raw_text)
    except ExtractionError as exc:
        document.status = "failed"
        document.error_message = f"AI extraction failed: {exc}"
        db.commit()
        db.refresh(document)
        logger.error("ai_extraction_failed", extra={"document_id": document.id, "error": str(exc)})
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    extracted = ExtractedData(
        id=str(uuid.uuid4()),
        document_id=document.id,
        structured_json=validated_data.model_dump(),
        model_used=usage["model"],
        input_tokens=usage["input_tokens"],
        output_tokens=usage["output_tokens"],
    )
    document.status = "completed"

    db.add(extracted)
    db.commit()
    db.refresh(document)

    return _to_response(document)


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(document_id: str, db: Session = Depends(get_db)):
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    return _to_response(document)


@router.get("", response_model=list[DocumentListItem])
def list_documents(db: Session = Depends(get_db), limit: int = 50):
    documents = db.execute(select(Document).order_by(Document.created_at.desc()).limit(limit)).scalars().all()
    return documents


def _to_response(document: Document) -> DocumentResponse:
    structured = document.extracted_data.structured_json if document.extracted_data else None
    return DocumentResponse(
        id=document.id,
        filename=document.filename,
        status=document.status,
        ocr_method=document.ocr_method,
        created_at=document.created_at,
        structured_data=structured,
        error_message=document.error_message,
    )
