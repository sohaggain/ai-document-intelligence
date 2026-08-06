# Testing

## Test Levels

### Unit Tests (`tests/unit/`)

Fast, no external dependencies (no database, no network, no Tesseract binary required for the error-path tests included here).

- `test_ocr.py` — validates error handling for unsupported content types and corrupted files.
- `test_schemas.py` — validates the `DocumentExtractionSchema` accepts fully-populated data, accepts all-null data (the "nothing confidently extracted" case), and rejects invalid types.

Run:
```bash
pytest tests/unit -v
```

### Integration Tests (`tests/integration/`)

Exercise the full FastAPI request/response cycle against a real (SQLite, file-based) database, with the OCR and Claude AI layers mocked so tests are deterministic and don't require API credits or Tesseract.

- Upload rejects unsupported file types (`415`).
- Successful upload → OCR → AI extraction → persistence → `201` with structured data.
- Fetching a nonexistent document returns `404`.
- Listing documents returns the expected shape.

Run:
```bash
pytest tests/integration -v
```

### Full Suite with Coverage

```bash
pytest --cov=src --cov-report=term-missing
```

## What Is Intentionally Not Covered by Automated Tests

- Real Tesseract OCR accuracy against actual scanned documents — this requires visual inspection of sample documents and is a manual QA step, not a deterministic assertion.
- Real Claude API call behavior/latency — mocked in integration tests to keep CI fast, free, and deterministic. Manually test one real upload against a live `ANTHROPIC_API_KEY` before deploying.

## Manual QA Checklist Before Release

- [ ] Upload a native-text PDF invoice → confirm `ocr_method: "native_pdf"`.
- [ ] Upload a scanned/image-based PDF → confirm `ocr_method: "tesseract"` and reasonable field extraction.
- [ ] Upload a JPEG receipt photo → confirm extraction handles a lower-quality image gracefully (nulls for illegible fields, not hallucinated values).
- [ ] Re-upload the exact same file → confirm the existing record is returned, not a duplicate, and no second Claude API call is made (check logs for `duplicate_upload_detected`).
- [ ] Upload a non-document file (e.g., a `.zip`) → confirm `415`.
- [ ] Upload a corrupted PDF → confirm `422` with a clear error message.

## CI

See `.github/workflows/ci.yml` — runs linting and the full unit + integration test suite on every push and pull request.
