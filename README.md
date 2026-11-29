# InvoicePilot – Person 2: Database & Storage Guide

## 1. Introduction

Welcome to InvoicePilot!

You are responsible for **Person 2 – Database & Storage Management** in the InvoicePilot project.

Your responsibility is to manage how invoice information is stored, retrieved, updated and deleted in the database.

The database module has already been developed and tested. Your job is to set it up on your laptop, understand the implementation, verify that it works, and integrate it into the team's shared GitHub repository when available.

---

## 2. What Has Already Been Developed?

The following work has been completed for you.

### A. Database Configuration – `database.py`

- SQLite database connection.
- SQLAlchemy engine configuration.
- Database session management.
- Base class for database models.
- Database session dependency using `get_db()`.

### B. Database Models – `models.py`

Three database models have been implemented.

**1. Invoice**

Stores:
- Invoice ID
- File path
- Upload timestamp
- Invoice status
- Duplicate information
- Anomaly information and score

**2. ExtractedField**

Stores:
- Invoice ID
- Field name
- Original extracted value
- Corrected value
- OCR confidence score

**3. ValidationResult**

Stores:
- Invoice ID
- Validation rule
- Pass/fail status
- Validation message

### C. CRUD Operations – `crud.py`

The following functions are implemented:

| Function | Purpose |
|---|---|
| `create_invoice()` | Create an invoice record |
| `get_invoice()` | Retrieve an invoice |
| `get_all_invoices()` | Retrieve invoices with pagination |
| `update_invoice()` | Update invoice information |
| `delete_invoice()` | Delete an invoice |
| `create_extracted_field()` | Save extracted OCR data |
| `update_extracted_field()` | Correct extracted information |
| `create_validation_result()` | Save validation results |
| `get_validation_results()` | Retrieve validation results |

### D. Pydantic Schemas – `schemas.py`

The following schemas are available:

- InvoiceCreate
- InvoiceUpdate
- InvoiceResponse
- ExtractedFieldCreate
- ExtractedFieldResponse
- ValidationResultCreate
- ValidationResultResponse

These define the data structures used for communication between the API and database.

---

## 3. Current Project Structure

```text
backend/
│
├── app/
│   ├── __init__.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   └── crud.py
│
├── tests/
│   ├── __init__.py
│   ├── test_database.py
│   ├── test_crud.py
│   └── test_schemas.py
│
├── venv/
├── invoicepilot.db
├── requirements.txt
├── .gitignore
└── README.md
```

The `README_PERSON_2.md` file is this additional handover guide.

---

## 4. How to Run the Project on Your Laptop

You do not need the original developer's virtual environment or database file.

Follow these steps.

### Step 1: Install Python

Install Python and make sure it is accessible through your terminal.

### Step 2: Open the backend folder

Open the InvoicePilot project in VS Code.

Open the terminal inside the `backend` directory.

### Step 3: Create a virtual environment

```powershell
python -m venv venv
```

### Step 4: Activate the environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 5: Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### Step 6: Create the database

```powershell
python -c "from app.database import Base, engine; from app import models; Base.metadata.create_all(bind=engine); print('Database created successfully!')"
```

This automatically creates a local SQLite database named:

`invoicepilot.db`

### Step 7: Verify database tables

```powershell
python -c "from sqlalchemy import inspect; from app.database import engine; print(inspect(engine).get_table_names())"
```

Expected tables:

```text
['fields', 'invoices', 'validation_results']
```

### Step 8: Run all tests

```powershell
python -m pytest -v
```

The existing test suite contains 12 tests.

All 12 should pass before integration.

---

## 5. Your Responsibilities Going Forward

The initial database implementation is complete. Your remaining responsibilities are:

### Task 1: Understand the database code

Go through:

- database.py
- models.py
- schemas.py
- crud.py

Understand what each file does and how the functions interact.

You should be able to explain the three database tables and their relationships.

### Task 2: Coordinate with Person 1

Person 1 is responsible for the FastAPI backend.

You need to coordinate with them to connect your database functions to the API endpoints.

For example:

| API endpoint | Database responsibility |
|---|---|
| POST `/upload` | Save invoice information |
| GET `/invoices` | Retrieve all invoices |
| GET `/invoices/{id}` | Retrieve a particular invoice |
| PUT `/invoices/{id}` | Update invoice information |
| POST `/invoices/{id}/approve` | Update invoice status |
| GET `/export/csv` | Retrieve invoice information for export |

Do not independently modify Person 1's API files without coordinating with them.

### Task 3: Coordinate with Person 3

Person 3 is responsible for OCR and validation.

You need to coordinate on how OCR-extracted fields and validation results will be passed to your database functions.

For example:

- Receive extracted invoice fields.
- Save extracted values.
- Store confidence scores.
- Save validation results.
- Support corrected values after manual review.

### Task 4: Integration testing

Once the modules are combined:

- Test invoice uploads.
- Verify invoice records are saved.
- Verify extracted fields are stored.
- Verify validation results are stored.
- Test invoice updates.
- Test invoice retrieval.
- Test approval and deletion.
- Check that database relationships work correctly.

### Task 5: GitHub integration

When the shared GitHub repository is available:

1. Clone the team's repository.
2. Create your database feature branch.
3. Add your database module files.
4. Do not push your `venv/` folder.
5. Do not push your local `invoicepilot.db`.
6. Do not push datasets or model weights.
7. Commit your changes.
8. Open a Pull Request.
9. Coordinate with Person 1 before merging.

Suggested branch name:

`feature/database`

---

## 6. Important Rules

1. Do not rename database tables or columns without discussing changes with the team.
2. Do not independently change the database schema after integration.
3. Do not commit your virtual environment.
4. Do not commit your local SQLite database.
5. Run the test suite before pushing code.
6. Coordinate with Person 1 and Person 3 before changing shared interfaces.
7. Keep your database functions reusable so other modules can import them.

---

## 7. Final Deliverables

Your Person 2 responsibilities should ultimately include:

- Working SQLite database configuration.
- Three SQLAlchemy database models.
- Complete CRUD operations.
- Pydantic schemas.
- Database integration with FastAPI.
- Storage of OCR-extracted information.
- Storage of validation results.
- Database testing.
- Integration testing.
- Documentation.

---

## 8. Current Development Status

The initial database module has already been implemented and tested.

| Component | Status |
|---|---|
| Database connection | Complete |
| Invoice model | Complete |
| ExtractedField model | Complete |
| ValidationResult model | Complete |
| CRUD operations | Complete |
| Pydantic schemas | Complete |
| Database tests | Complete |
| CRUD tests | Complete |
| Schema tests | Complete |
| Initial test suite | 12/12 passed |
| Local setup on your laptop | To be completed |
| FastAPI integration | Pending |
| Full team integration testing | Pending |

**Your immediate next step:** Set up the provided module on your own laptop, run all 12 tests, understand the existing implementation, and then coordinate with Person 1 for backend integration.

Welcome to the InvoicePilot development team!