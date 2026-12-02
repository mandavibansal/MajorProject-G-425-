# InvoicePilot backend (G425)

Upload an invoice (JPG/PNG/PDF) -> OCR -> extract 6 fields -> validate -> duplicate + anomaly checks
-> `AUTO_OK` or `NEEDS_REVIEW` -> human edit/approve -> SQLite -> CSV.

No model training. Extraction = **OCR text + LLM** (any OpenAI-compatible API), with a **rule-based fallback**
that is used when no API key is set or the LLM fails.

## Run
```bash
pip install -r requirements.txt        # also needs the tesseract binary (apt install tesseract-ocr)
cp .env.example .env                   # optional: add LLM_API_KEY
uvicorn app.main:app --reload          # docs at http://localhost:8000/docs
pytest                                 # 16 tests
python scripts/make_samples.py samples # synthetic test invoices
```

## Modules (blueprint -> file)
| Module | File | Notes |
|---|---|---|
| M1 Preprocessing | `app/modules/preprocess.py` | PyMuPDF render, resize, denoise, deskew; original kept |
| M2 OCR | `app/modules/ocr.py` | Tesseract default, PaddleOCR via `OCR_ENGINE=paddle`; words + boxes + conf |
| M3 Extraction | `app/modules/extract.py` | LLM on OCR text, rules fallback; confidence from OCR conf of source words |
| M4 Validation | `app/modules/validate.py` | required fields, date, positive amounts, subtotal+tax=total |
| M5 Duplicates | `app/modules/duplicates.py` | file hash, image hash (re-scan), RapidFuzz on vendor/number |
| M6 Anomaly | `app/modules/anomaly.py` | Isolation Forest once 20+ invoices exist; robust rule before that |
| Decision | `app/pipeline.py` | any failed rule / low confidence / duplicate / anomaly -> NEEDS_REVIEW |
| API + DB | `app/main.py`, `app/db.py` | FastAPI + SQLAlchemy (SQLite; change `DATABASE_URL` for PostgreSQL) |

## API
`POST /invoices` · `GET /invoices?status=NEEDS_REVIEW` · `GET /invoices/{id}` · `GET /invoices/{id}/image`
· `PATCH /invoices/{id}` (human correction, re-runs checks) · `POST /invoices/{id}/approve` (`?force=true` to
override open problems) · `POST /invoices/{id}/reject` · `GET /export.csv`

## Honest limits
- Tested only on synthetic invoices and the unit tests; run the OCR comparison (Tesseract vs Paddle) and
  measure field accuracy on ~20 real invoices before the report.
- Rule fallback is English only and works best on "Label: value" layouts. The LLM path was tested with a
  mocked API, not a live key.
- Isolation Forest needs real history to be meaningful; below 20 invoices a simple rule is used.
- No auth (out of scope per blueprint). Frontend not built yet.
