from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app import crud

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSession = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


def setup_function():
    Base.metadata.create_all(bind=engine)


def teardown_function():
    Base.metadata.drop_all(bind=engine)


def test_invoice_crud():
    db = TestingSession()

    try:
   
        invoice = crud.create_invoice(db, "uploads/test_invoice.pdf")
        assert invoice.id is not None
        assert invoice.status == "pending"

        fetched = crud.get_invoice(db, invoice.id)
        assert fetched.file_path == "uploads/test_invoice.pdf"

        field = crud.create_extracted_field(
            db, invoice.id, "total", "1500", 0.95
        )
        assert field.extracted_value == "1500"

        updated_field = crud.update_extracted_field(
            db, field.id, "1600"
        )
        assert updated_field.corrected_value == "1600"

        result = crud.create_validation_result(
            db, invoice.id, "total_check", True, "Total is valid"
        )
        assert result.passed is True

        results = crud.get_validation_results(db, invoice.id)
        assert len(results) == 1

        updated_invoice = crud.update_invoice(
            db, invoice.id, {"status": "approved"}
        )
        assert updated_invoice.status == "approved"

        assert crud.delete_invoice(db, invoice.id) is True
        assert crud.get_invoice(db, invoice.id) is None

    finally:
        db.close()

def test_get_all_invoices_and_pagination():
    db = TestingSession()

    try:
        crud.create_invoice(db, "invoice1.pdf")
        crud.create_invoice(db, "invoice2.pdf")
        crud.create_invoice(db, "invoice3.pdf")

        invoices = crud.get_all_invoices(db, skip=0, limit=2)
        assert len(invoices) == 2

        remaining = crud.get_all_invoices(db, skip=2, limit=2)
        assert len(remaining) == 1

    finally:
        db.close()


def test_missing_records():
    db = TestingSession()

    try:
        assert crud.get_invoice(db, 999) is None
        assert crud.update_invoice(db, 999, {"status": "approved"}) is None
        assert crud.delete_invoice(db, 999) is False

    finally:
        db.close()
