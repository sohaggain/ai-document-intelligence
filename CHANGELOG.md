# Changelog

All notable changes to this project are documented here.

## [1.0.0] — 2026-08-06

### Added
- Initial release.
- FastAPI service with `POST /documents/upload`, `GET /documents/{id}`, `GET /documents`, `GET /health`.
- Dual-path OCR: native PDF text extraction (PyMuPDF) with Tesseract OCR fallback for scans/images.
- Claude-powered structured extraction using tool-use / enforced JSON schema.
- Pydantic schema validation of all LLM output before persistence (untrusted-output boundary).
- PostgreSQL persistence via SQLAlchemy (`documents`, `extracted_data` tables).
- File-hash based idempotency (duplicate uploads return the existing record, no duplicate LLM calls).
- Structured JSON logging across the pipeline.
- Dockerfile + docker-compose stack (API + PostgreSQL).
- Unit and integration test suites (12 tests, mocked OCR/AI layers for CI).
- GitHub Actions CI (lint + test).
- Full documentation set: architecture, setup, API reference, security, testing.
