# Security

## Secrets Management

- All credentials (`ANTHROPIC_API_KEY`, `DATABASE_URL`) are loaded from environment variables via `pydantic-settings`. None are hardcoded in source.
- `.env` is git-ignored; only `.env.example` (no real values) is committed.
- In production, prefer a secrets manager (AWS Secrets Manager, Doppler, Vault) over a plain `.env` file, injecting values as environment variables at container start.

## Input Validation

- Upload content-type is checked against an explicit allow-list (`application/pdf`, `image/png`, `image/jpeg`, `image/jpg`, `image/webp`) before any processing occurs.
- Upload size is enforced (`MAX_UPLOAD_SIZE_MB`) before the file is written to disk or sent to OCR, preventing resource-exhaustion via oversized uploads.
- Uploaded files are written to disk keyed by their SHA-256 hash, not by user-supplied filename — this avoids path traversal via a crafted filename.

## LLM Output Trust Boundary

- Claude's structured output is treated as **untrusted input**, not as ground truth. It is validated against `DocumentExtractionSchema` (Pydantic) before being persisted or returned. Malformed output is rejected with a `502` rather than silently stored.
- The system prompt explicitly instructs the model not to hallucinate values and to return `null` for uncertain fields, but this is a quality control, not a security control — the schema validation is the actual enforced boundary.
- **Prompt injection**: the OCR'd document text is user-controlled content and is inserted verbatim into the extraction prompt. Because the model is constrained to a specific tool schema (structured output only, no free-text response consumed downstream), a prompt-injection attempt embedded in a document has a much narrower blast radius than it would against a free-text chat response — the worst case is manipulated field values, which are still schema-validated types. This is not a complete mitigation; do not use extracted `notes`/`confidence_notes` fields as executable instructions elsewhere in your system.

## Database Security

- All queries go through the SQLAlchemy ORM with parameter binding — no raw string-interpolated SQL anywhere in the codebase, which eliminates SQL injection risk for the included endpoints.
- `documents.file_hash` has a unique constraint, enforced at the database level (not just application logic).

## Authentication & Authorization

- **Not included in this version.** The API is currently unauthenticated, which is appropriate for local development and demos only.
- Before any production deployment, add one of:
  - API key header validation (simplest — a FastAPI dependency checking a shared secret header).
  - OAuth2/JWT bearer tokens (for multi-tenant or user-scoped access).
  - Network-level restriction (private VPC / VPN-only access) if the service is purely internal.

## Data Privacy / PII

- Uploaded documents may contain PII (names, addresses, account numbers) depending on the document type. This service stores both the raw OCR text and the structured extraction in the database — apply your organization's data retention and encryption-at-rest policies to the PostgreSQL instance accordingly.
- No data is sent anywhere except: (1) your configured PostgreSQL instance, and (2) the Anthropic API for extraction. No third-party analytics or logging services are called.

## Rate Limiting

- Not implemented at the application layer in this version. If exposing this API publicly, add rate limiting (e.g., via a reverse proxy like Nginx/Traefik, or `slowapi`) to prevent abuse and control LLM cost exposure.

## Dependency Security

- Dependencies are pinned in `requirements.txt`. Run `pip audit` periodically and keep dependencies current, particularly `anthropic`, `fastapi`, and `sqlalchemy`.
