"""Unit tests for src.schemas — validating the structured extraction schema."""

import pytest
from pydantic import ValidationError

from src.schemas import DocumentExtractionSchema, LineItem


def test_schema_accepts_fully_populated_data():
    data = DocumentExtractionSchema(
        document_type="invoice",
        vendor_name="Acme Supplies",
        document_number="INV-1042",
        document_date="2026-03-14",
        currency="USD",
        subtotal=100.0,
        tax=8.5,
        total_amount=108.5,
        line_items=[LineItem(description="Widget", quantity=2, unit_price=50.0, total=100.0)],
    )
    assert data.vendor_name == "Acme Supplies"
    assert len(data.line_items) == 1


def test_schema_allows_all_fields_null():
    # A document where nothing could be confidently extracted should still validate.
    data = DocumentExtractionSchema()
    assert data.vendor_name is None
    assert data.line_items == []


def test_schema_rejects_wrong_type_for_numeric_field():
    with pytest.raises(ValidationError):
        DocumentExtractionSchema(total_amount="not a number")


def test_line_item_defaults_to_none_fields():
    item = LineItem()
    assert item.description is None
    assert item.quantity is None
