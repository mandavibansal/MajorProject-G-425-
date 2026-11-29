from datetime import datetime

import pytest
from pydantic import ValidationError

from app.schemas import (
    InvoiceCreate,
    InvoiceUpdate,
    InvoiceResponse,
    ExtractedFieldResponse,
    ValidationResultResponse
)


def test_invoice_create():
    invoice = InvoiceCreate(
        file_path="uploads/test.pdf"
    )

    assert invoice.file_path == "uploads/test.pdf"
    assert invoice.status == "pending"


def test_invoice_update():
    update = InvoiceUpdate(
        status="approved"
    )

    assert update.status == "approved"


def test_invalid_invoice():
    with pytest.raises(ValidationError):
        InvoiceCreate()


def test_empty_invoice_response_lists():
    invoice = InvoiceResponse(
        id=1,
        file_path="uploads/test.pdf",
        uploaded_at=datetime.now(),
        status="pending",
        is_duplicate=False,
        is_anomaly=False
    )

    assert invoice.fields == []
    assert invoice.validation_results == []


def test_extracted_field_response():
    field = ExtractedFieldResponse(
        id=1,
        invoice_id=1,
        field_name="total",
        extracted_value="1500",
        corrected_value=None,
        confidence=0.95
    )

    assert field.field_name == "total"
    assert field.extracted_value == "1500"
    assert field.confidence == 0.95


def test_validation_result_response():
    result = ValidationResultResponse(
        id=1,
        invoice_id=1,
        rule="total_check",
        passed=True,
        message="Total is valid"
    )

    assert result.rule == "total_check"
    assert result.passed is True
