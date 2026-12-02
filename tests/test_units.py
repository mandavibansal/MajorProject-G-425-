from decimal import Decimal

from app.modules import validate
from app.modules.parsing import parse_amount, parse_date


def test_parse_amount():
    assert parse_amount("$1,234.50") == Decimal("1234.50")
    assert parse_amount("1.234,50") == Decimal("1234.50")
    assert parse_amount("12,50") == Decimal("12.50")
    assert parse_amount("Rs. 99") == Decimal("99")
    assert parse_amount("abc") is None


def test_parse_date():
    assert parse_date("10 Mar 2025").isoformat() == "2025-03-10"
    assert parse_date("03/04/2025").isoformat() == "2025-04-03"  # day first by default
    assert parse_date("2025-03-10").isoformat() == "2025-03-10"
    assert parse_date("March 5, 2025").isoformat() == "2025-03-05"
    assert parse_date("31/02/2025") is None


def test_validate_rules():
    ok = validate.validate({"vendor": "A", "invoice_number": "1", "date": "2025-03-10",
                            "subtotal": 100.0, "tax": 8.0, "total": 108.0})
    assert all(r["status"] != "fail" for r in ok)
    bad = validate.validate({"vendor": "A", "invoice_number": "1", "date": "2999-01-01",
                             "subtotal": 100.0, "tax": 8.0, "total": 150.0})
    failed = {r["rule"] for r in bad if r["status"] == "fail"}
    assert failed == {"date_format", "subtotal_plus_tax_equals_total"}
    assert any(r["rule"] == "vendor_present" and r["status"] == "fail"
               for r in validate.validate({"total": 5.0}))
