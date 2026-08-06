"""Unit tests for src.ocr.extractor.

These tests avoid requiring a real Tesseract binary or real PDF/image files
by testing the pure-logic branches and error handling directly.
"""

import pytest

from src.ocr.extractor import extract_text, OCRExtractionError


def test_extract_text_rejects_unsupported_content_type():
    with pytest.raises(OCRExtractionError, match="Unsupported content type"):
        extract_text(b"some bytes", "application/zip")


def test_extract_text_rejects_corrupted_pdf():
    with pytest.raises(OCRExtractionError, match="Failed to open PDF"):
        extract_text(b"not a real pdf", "application/pdf")


def test_extract_text_rejects_corrupted_image():
    with pytest.raises(OCRExtractionError, match="Failed to open image"):
        extract_text(b"not a real image", "image/png")
