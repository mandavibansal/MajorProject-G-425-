from sqlalchemy import inspect

from app.database import Base, engine, SessionLocal
from app import models


def test_database_tables_exist():
    inspector = inspect(engine)
    tables = inspector.get_table_names()

    assert "invoices" in tables
    assert "fields" in tables
    assert "validation_results" in tables


def test_database_session():
    db = SessionLocal()

    try:
        assert db is not None
        assert db.bind == engine
    finally:
        db.close()


def test_models_registered():
    tables = Base.metadata.tables

    assert "invoices" in tables
    assert "fields" in tables
    assert "validation_results" in tables
