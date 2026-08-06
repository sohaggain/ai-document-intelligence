# Architecture

## Overview

AI Document Intelligence is a synchronous request/response pipeline: a client uploads a document, and the API returns the structured extraction result once OCR and AI processing complete. There is no background queue in this version (see Limitations in the README) — every stage runs inline within the request.

## Pipeline Stages

```mermaid
flowchart TD
    A[Client uploads file] --> B{Content-Type allowed?}
    B -->|no| B1[415 Unsupported Media Type]
    B -->|yes| C{Size within limit?}
    C -->|no| C1[413 Payload Too Large]
    C -->|yes| D[Compute SHA-256 hash]
    D --> E{Hash already processed?}
    E -->|yes| E1[Return existing record]
    E -->|no| F[Persist file to disk]
    F --> G[OCR Extraction]
    G -->|PDF with text layer| G1[Native text via PyMuPDF]
    G -->|scanned PDF / image| G2[Tesseract OCR]
    G1 --> H[Save Document row: raw_text, ocr_method]
    G2 --> H
    G -->|failure| G3[Save Document row: status=failed] --> G4[422 response]
    H --> I[Claude structured extraction]
    I --> J{Pydantic validation passes?}
    J -->|no| J1[Save Document row: status=failed] --> J2[502 response]
    J -->|yes| K[Save ExtractedData row]
    K --> L[Document status=completed]
    L --> M[201 response with structured_data]
```

## AI Architecture

- **Model**: Anthropic Claude (configurable via `CLAUDE_MODEL`, default `claude-sonnet-4-6`).
- **Prompt strategy**: a fixed system prompt (`prompts/system_prompt.txt`) establishes extraction rules (never hallucinate, normalize dates only when unambiguous, no currency conversion). The per-request prompt (`prompts/extraction_prompt.txt`) injects only the OCR'd document text.
- **Structured output**: enforced via Anthropic's tool-use feature — the model is forced to call a `record_extracted_document_data` tool whose `input_schema` is generated directly from the `DocumentExtractionSchema` Pydantic model, so the target schema is defined once and cannot drift between the prompt and the validator.
- **Guardrails**: the tool call's `input` is never trusted directly — it is re-validated with `DocumentExtractionSchema.model_validate(...)`. If validation fails, the document is marked `failed` with the OCR text still preserved, rather than silently persisting malformed data.
- **Memory**: none — each extraction is a single stateless call. There is no conversation history or cross-document memory, which is appropriate for a per-document extraction task.
- **Retry**: Claude API connection errors and rate limits are retried up to 3 times with exponential backoff (`tenacity`) before surfacing an error to the client.

## Database Design

```mermaid
erDiagram
    DOCUMENTS ||--o| EXTRACTED_DATA : has
    DOCUMENTS {
        string id PK
        string filename
        string content_type
        string file_hash UK
        int file_size_bytes
        text raw_text
        string ocr_method
        string status
        text error_message
        datetime created_at
    }
    EXTRACTED_DATA {
        string id PK
        string document_id FK
        json structured_json
        string model_used
        int input_tokens
        int output_tokens
        datetime created_at
    }
```

- `documents.file_hash` is unique and indexed — this is what powers the idempotency check (re-uploading the same file returns the existing record instead of reprocessing and re-billing an LLM call).
- `extracted_data` is 1:1 with `documents` via a unique foreign key. It is only created once extraction succeeds; a `failed` document has no `extracted_data` row, but its `raw_text` is preserved for retry/debugging.
- Token usage is stored per extraction to support cost tracking (see README → Cost Considerations).

## Why This Architecture

- **Native-text-first OCR**: many business PDFs already contain a text layer. Running Tesseract on those unnecessarily would be slower and less accurate than reading the layer directly, so PyMuPDF native extraction is tried first and Tesseract is only used as a fallback for scanned documents.
- **Tool-use for structured output** instead of asking the model to return raw JSON in a text block: tool-use responses are schema-constrained by the API itself, which meaningfully reduces malformed output compared to free-text JSON that has to be parsed.
- **Synchronous processing**: appropriate for the current scope (low-to-moderate volume, one document at a time). A queue-based async design is the documented next step for higher volume (see README → Future Improvements).
