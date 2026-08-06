# Setup Guide

## Option A — Docker (recommended)

1. Copy the environment template and fill in your Anthropic API key:
   ```bash
   cp .env.example .env
   ```
2. Start the stack:
   ```bash
   docker compose -f docker/docker-compose.yml up --build
   ```
3. The API is available at `http://localhost:8000`, docs at `http://localhost:8000/docs`.

This option requires no local Tesseract or PostgreSQL install — both run inside containers.

## Option B — Local Python environment

### Prerequisites

- Python 3.11+
- PostgreSQL 15+ running locally (or accessible remotely)
- Tesseract OCR installed on your system:
  - Ubuntu/Debian: `sudo apt install tesseract-ocr`
  - macOS: `brew install tesseract`
  - Windows: install from the [UB-Mannheim Tesseract build](https://github.com/UB-Mannheim/tesseract/wiki) and set `TESSERACT_CMD` in `.env` to the installed `tesseract.exe` path.
- Poppler (required by `pdf2image`/PyMuPDF's rendering path):
  - Ubuntu/Debian: `sudo apt install poppler-utils`
  - macOS: `brew install poppler`

### Steps

```bash
git clone <YOUR_GITHUB_URL>
cd ai-document-intelligence

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# edit .env: set ANTHROPIC_API_KEY and DATABASE_URL

# create the database (adjust credentials as needed)
psql -U postgres -f scripts/init_db.sql

# run the app (tables auto-created in development mode)
python -m src.main
```

The API will be live at `http://localhost:8000`.

## Verifying the Setup

```bash
curl http://localhost:8000/health
# → {"status": "ok"}
```

Then try an upload:

```bash
curl -X POST http://localhost:8000/documents/upload \
  -F "file=@/path/to/sample-invoice.pdf"
```

See [`docs/api.md`](api.md) for the full API reference and [`examples/sample_request.md`](../examples/sample_request.md) for a worked example.
