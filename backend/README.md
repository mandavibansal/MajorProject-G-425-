# InvoicePilot – Database Module

## Overview

This module handles database and storage operations for InvoicePilot.

## Technology Stack

- Python
- SQLite
- SQLAlchemy
- Pydantic
- Pytest

## Project Structure

backend/
├── app/
│   ├── __init__.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   └── crud.py
├── tests/
│   ├── __init__.py
│   ├── test_database.py
│   ├── test_crud.py
│   └── test_schemas.py
├── requirements.txt
└── README.md

## Setup Instructions

### 1. Install Python

Install a compatible Python version.

### 2. Create virtual environment

Windows:

python -m venv venv

### 3. Activate environment

Windows PowerShell:

.\venv\Scripts\Activate.ps1

### 4. Install dependencies

python -m pip install -r requirements.txt

### 5. Create database tables

Run from the backend directory:

python -c "from app.database import Base, engine; from app import models; Base.metadata.create_all(bind=engine); print('Database created successfully!')"

### 6. Run tests

python -m pytest -v

## Database Tables

- invoices
- fields
- validation_results

The SQLite database is generated locally as invoicepilot.db.

## Main CRUD Functions

- create_invoice()
- get_invoice()
- get_all_invoices()
- update_invoice()
- delete_invoice()
- create_extracted_field()
- update_extracted_field()
- create_validation_result()
- get_validation_results()

## Notes

- Do not share the virtual environment.
- The database file is generated separately on each machine.
- Run tests before integrating this module into the main application.
