# Example: Uploading and Retrieving a Document

## 1. Upload an invoice PDF

```bash
curl -X POST http://localhost:8000/documents/upload \
  -F "file=@sample-invoice.pdf"
```

Response:

```json
{
  "id": "b3f1c2d4-6a9e-4d2a-9c1e-2f6a1b3d4e5f",
  "filename": "sample-invoice.pdf",
  "status": "completed",
  "ocr_method": "native_pdf",
  "created_at": "2026-08-06T10:15:00Z",
  "structured_data": {
    "document_type": "invoice",
    "vendor_name": "Acme Supplies Ltd.",
    "document_number": "INV-1042",
    "document_date": "2026-03-14",
    "due_date": "2026-04-13",
    "currency": "USD",
    "subtotal": 450.0,
    "tax": 38.25,
    "total_amount": 488.25,
    "line_items": [
      { "description": "Office chairs", "quantity": 3, "unit_price": 150.0, "total": 450.0 }
    ],
    "notes": null,
    "confidence_notes": null
  },
  "error_message": null
}
```

## 2. Retrieve it later by ID

```bash
curl http://localhost:8000/documents/b3f1c2d4-6a9e-4d2a-9c1e-2f6a1b3d4e5f
```

## 3. List recent documents

```bash
curl http://localhost:8000/documents?limit=10
```

## 4. Feed the result into n8n / Make / Zapier

The `POST /documents/upload` endpoint can be called directly from an HTTP Request node in n8n (or equivalent in Make/Zapier) as part of a larger automation — e.g., "watch a Google Drive folder for new PDFs → upload here → write `structured_data` fields into a Google Sheet or CRM record."
