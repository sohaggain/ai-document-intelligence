"""Pydantic models: API request/response shapes and the structured-extraction target schema."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class LineItem(BaseModel):
    description: Optional[str] = None
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    total: Optional[float] = None


class DocumentExtractionSchema(BaseModel):
    """The target structured shape the LLM must populate.

    Fields are intentionally optional — if a field is not present in the
    document, the model is instructed to return null rather than guess.
    This schema covers the common invoice/receipt/purchase-order case; for a
    different document type, define an alternate schema and pass it into
    `document_ai.extract_structured_data`.
    """

    document_type: Optional[str] = Field(
        default=None, description="e.g. invoice, receipt, purchase_order, form, contract"
    )
    vendor_name: Optional[str] = None
    document_number: Optional[str] = None
    document_date: Optional[str] = Field(default=None, description="ISO 8601 date if determinable")
    due_date: Optional[str] = None
    currency: Optional[str] = None
    subtotal: Optional[float] = None
    tax: Optional[float] = None
    total_amount: Optional[float] = None
    line_items: list[LineItem] = Field(default_factory=list)
    notes: Optional[str] = None
    confidence_notes: Optional[str] = Field(
        default=None, description="Model's own notes on any fields it was uncertain about"
    )


class DocumentResponse(BaseModel):
    id: str
    filename: str
    status: str
    ocr_method: str
    created_at: datetime
    structured_data: Optional[dict] = None
    error_message: Optional[str] = None

    model_config = {"from_attributes": True}


class DocumentListItem(BaseModel):
    id: str
    filename: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}
