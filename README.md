# AI Document Intelligence

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-teal.svg)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue.svg)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

Turn unstructured PDFs, scanned images, and photographed documents into validated, structured JSON — automatically stored in PostgreSQL.

## Table of Contents

- [Project Overview](#project-overview)
- [Business Problem](#business-problem)
- [Solution](#solution)
- [Key Features](#key-features)
- [Use Cases](#use-cases)
- [System Architecture](#system-architecture)
- [Workflow](#workflow)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Environment Variables](#environment-variables)
- [API Documentation](#api-documentation)
- [AI Architecture](#ai-architecture)
- [Database Design](#database-design)
- [Testing](#testing)
- [Security](#security)
- [Error Handling](#error-handling)
- [Monitoring & Observability](#monitoring--observability)
- [Cost Considerations](#cost-considerations)
- [Limitations](#limitations)
- [Future Improvements](#future-improvements)
- [Troubleshooting](#troubleshooting)
- [Author](#author)
- [License](#license)

## Project Overview

**AI Document Intelligence** is a document processing pipeline that accepts PDFs and images (invoices, receipts, forms, contracts, ID documents), extracts raw text using OCR, converts that text into a validated structured JSON payload using an LLM, and persists both the raw extraction and the structured result in PostgreSQL.

It is built as a reusable backend service (FastAPI) rather than a one-off script, so it can sit behind a frontend, a CRM, or an automation platform such as n8n/Make/Zapier.

**Who it's for:** businesses that manually re-key data from invoices, receipts, purchase orders, or forms into a database, spreadsheet, or CRM.

## Business Problem

Manual data entry from documents is slow, error-prone, and does not scale. Teams processing invoices, receipts, or intake forms typically spend hours per week transcribing fields (vendor name, dates, totals, line items) by hand, with no audit trail of what the source document actually said.

## Solution

This service automates the pipeline:

1. Accept a document upload (PDF or image).
2. Extract raw text via OCR (native PDF text extraction when available, Tesseract OCR fallback for scans/images).
3. Send the extracted text to an LLM (Anthropic Claude) with a strict JSON schema and ask it to return structured, validated fields.
4. Validate the LLM output against a Pydantic schema (rejecting malformed output rather than silently accepting it).
5. Persist the original file reference, raw OCR text, and structured JSON in PostgreSQL.
6. Expose the result via a REST API for downstream systems (CRM, accounting software, automation workflows).

## Key Features

- Dual-path OCR: native text extraction for text-based PDFs, Tesseract OCR for scanned PDFs/images.
- Schema-validated structured extraction using Claude's tool-use / structured output.
- Confidence-aware extraction — the model is instructed to return `null` rather than guess.
- Full audit trail: raw OCR text is stored alongside the structured result.
- REST API with OpenAPI/Swagger docs.
- Idempotent processing via file hash de-duplication.
- Dockerized, with a docker-compose stack (API + PostgreSQL).
- Structured logging and configurable log levels.

## Use Cases

- Automatically extracting vendor, date, and total from uploaded invoices for accounts payable.
- Digitizing receipts for expense reporting.
- Extracting structured fields from intake/registration forms.
- Feeding extracted JSON into a CRM or automation workflow (e.g., n8n) for downstream actions.

## System Architecture

```mermaid
flowchart TD
    Client[Client / Upload] -->|POST /documents/upload| API[FastAPI Service]
    API --> Store[Save file + compute hash]
    Store --> OCR[OCR Extraction Layer]
    OCR -->|native text| PDFText[PDF Text Layer]
    OCR -->|scanned/image| Tesseract[Tesseract OCR]
    PDFText --> RawText[Raw Extracted Text]
    Tesseract --> RawText
    RawText --> AI[Claude Structured Extraction]
    AI --> Validate[Pydantic Schema Validation]
    Validate -->|valid| DB[(PostgreSQL)]
    Validate -->|invalid| Reject[Return validation error]
    DB --> Response[JSON Response to Client]
```

## Workflow

```text
Upload document (PDF/image)
↓
Compute file hash (idempotency check)
↓
OCR extraction (native text or Tesseract)
↓
Claude structured extraction (JSON schema enforced)
↓
Pydantic validation
↓
Persist to PostgreSQL (raw text + structured JSON)
↓
Return structured JSON to client
```

## Tech Stack

| Category | Technology |
|---|---|
| Language | Python 3.11+ |
| Backend | FastAPI, Pydantic, SQLAlchemy, Alembic |
| AI | Anthropic Claude (structured/tool-use output) |
| OCR | Tesseract (pytesseract), PyMuPDF, pdf2image |
| Database | PostgreSQL |
| DevOps | Docker, docker-compose, GitHub Actions |
| Testing | pytest, httpx |
| Monitoring | Python `logging` (structured JSON logs) |

## Project Structure

```text
ai-document-intelligence/
├── src/
│   ├── main.py            # FastAPI app entrypoint
│   ├── config.py          # Environment-based settings
│   ├── database.py        # SQLAlchemy engine/session
│   ├── models.py          # ORM models (Document, ExtractedData)
│   ├── schemas.py         # Pydantic request/response + extraction schema
│   ├── ocr/extractor.py   # OCR extraction logic (PDF + image)
│   ├── ai/document_ai.py  # Claude structured extraction client
│   ├── api/routes.py      # API endpoints
│   └── utils/logger.py    # Structured logging setup
├── prompts/                # Externalized AI prompts
├── scripts/init_db.sql     # DB bootstrap
├── tests/unit/              # Unit tests (OCR, schema)
├── tests/integration/       # API integration tests
├── docker/                  # Dockerfile + docker-compose.yml
├── docs/                    # Architecture, setup, API, security docs
└── .github/workflows/ci.yml # Lint + test CI
```

## Installation

### Prerequisites

- Python 3.11+
- PostgreSQL 15+ (or use the provided docker-compose)
- Tesseract OCR installed on the host (`apt install tesseract-ocr` on Debian/Ubuntu) — not needed if using Docker
- An Anthropic API key

### Local Setup

```bash
git clone <YOUR_GITHUB_URL>
cd ai-document-intelligence
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in your values
# start PostgreSQL (or use docker-compose up db)
python -m src.main
```

The API will be available at `http://localhost:8000`, with interactive docs at `http://localhost:8000/docs`.

### Docker Setup

```bash
cp .env.example .env   # fill in your values
docker compose -f docker/docker-compose.yml up --build
```

## Environment Variables

See [`.env.example`](.env.example) for the full list. Key variables:

| Variable | Purpose |
|---|---|
| `ANTHROPIC_API_KEY` | Claude API key used for structured extraction |
| `DATABASE_URL` | PostgreSQL connection string |
| `MAX_UPLOAD_SIZE_MB` | Upload size limit |
| `LOG_LEVEL` | Logging verbosity |
| `TESSERACT_CMD` | Path to the tesseract binary (optional override) |

Never commit a real `.env` file. `.env` is git-ignored; only `.env.example` is committed.

## API Documentation

See [`docs/api.md`](docs/api.md) for the full endpoint reference. FastAPI also auto-generates OpenAPI/Swagger docs at `/docs` and `/redoc`.

## AI Architecture

See [`docs/architecture.md`](docs/architecture.md) for full detail on the prompt strategy, structured output enforcement, and guardrails against hallucinated fields.

## Database Design

Two core tables: `documents` (uploaded file metadata + raw OCR text) and `extracted_data` (validated structured JSON, linked 1:1 to a document). See [`docs/architecture.md`](docs/architecture.md#database-design) for the schema and ER diagram.

## Testing

```bash
pytest tests/unit          # fast, no external dependencies
pytest tests/integration   # requires a running test database
pytest --cov=src           # with coverage
```

See [`docs/testing.md`](docs/testing.md) for the full test plan.

## Security

See [`docs/security.md`](docs/security.md) for the full checklist. Highlights:

- No secrets in code or version control; all credentials via environment variables.
- Upload size and MIME-type validation before processing.
- LLM output is never trusted directly — it is parsed and validated against a strict Pydantic schema before storage.
- Parameterized queries via SQLAlchemy ORM (no raw SQL string interpolation).
- File hash de-duplication prevents redundant reprocessing and reduces API cost exposure.

## Error Handling

- OCR failures (corrupted file, unsupported format) return a `422` with a clear error message and are logged.
- Claude API failures (timeout, rate limit) are retried with exponential backoff (3 attempts) before surfacing a `502`.
- Malformed/incomplete LLM output that fails schema validation is rejected — the raw OCR text is still persisted so nothing is lost, but no structured record is created until extraction succeeds.

## Monitoring & Observability

- Structured JSON logging for every pipeline stage (upload received, OCR completed, AI extraction completed, DB write completed) with request IDs for tracing a single document through the pipeline.
- Token usage for each Claude call is logged to support cost tracking (see [`docs/cost-analysis.md`](docs/cost-analysis.md) is not included for this mini/technical project scope; cost notes are in this README's Cost Considerations section instead).

## Cost Considerations

- **LLM cost**: one Claude call per document, cost scales with extracted text length. Long documents should be chunked or truncated to control cost (see Limitations).
- **OCR cost**: Tesseract is free/open-source and runs locally — no per-page cost.
- **Infrastructure**: PostgreSQL and the API container can run on a small single instance for low-to-moderate volume; no benchmark numbers are claimed here since none have been measured.

## Limitations

- OCR accuracy depends on scan quality; low-resolution or skewed scans will reduce extraction accuracy.
- The default extraction schema is generic (invoice/receipt-style fields). Document types requiring a different schema need a schema update in `src/schemas.py`.
- No built-in queue/worker for high-volume async processing yet — requests are processed synchronously.
- No authentication layer is included by default (see `docs/security.md` for how to add one before production use).

## Future Improvements

- Add a background job queue (e.g., Celery + Redis) for async processing at scale.
- Add API key / OAuth authentication.
- Add per-document-type configurable extraction schemas.
- Add a reranking/confidence step to flag low-confidence extractions for human review.
- Add cost-tracking dashboard.

## Troubleshooting

See [`docs/troubleshooting.md`](docs/testing.md) — common issues covered: Tesseract not found, database connection errors, Claude API key issues, and PDF parsing failures.

## Author

**Sohag Gain**
AI Automation Engineer | AI Agent Engineer | AI Solutions Builder | Entrepreneur

- Website: https://sohaggain.com
- GitHub: https://github.com/sohaggain
- LinkedIn: https://www.linkedin.com/in/sohaggain/

## License

MIT License — see [LICENSE](LICENSE).
