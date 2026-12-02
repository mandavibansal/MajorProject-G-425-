"""FastAPI backend: upload -> extract -> validate -> review -> store -> export."""
import csv
import io
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from . import config
from .db import Invoice, make_engine, make_session_factory
from .pipeline import decide, process_upload, revalidate

engine = make_engine()
SessionLocal = make_session_factory(engine)
app = FastAPI(title="InvoicePilot", version="0.1")
MAX_UPLOAD = 15 * 1024 * 1024


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class Edit(BaseModel):
    vendor: str | None = None
    invoice_number: str | None = None
    date: str | None = None
    subtotal: float | None = None
    tax: float | None = None
    total: float | None = None


def _get(db, invoice_id: str) -> Invoice:
    inv = db.query(Invoice).filter(Invoice.invoice_id == invoice_id).first()
    if not inv:
        raise HTTPException(404, "invoice not found")
    return inv


@app.get("/health")
def health():
    return {"ok": True, "ocr_engine": config.OCR_ENGINE, "llm_enabled": bool(config.LLM_API_KEY)}


@app.post("/invoices", status_code=201)
async def upload(file: UploadFile = File(...), db=Depends(get_db)):
    data = await file.read()
    if not data:
        raise HTTPException(400, "empty file")
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "file too large (max 15 MB)")
    try:
        inv = process_upload(db, data, file.filename or "upload")
    except ValueError as e:
        raise HTTPException(422, str(e))
    return inv.to_dict()


@app.get("/invoices")
def list_invoices(status: str | None = None, limit: int = Query(100, le=500), db=Depends(get_db)):
    q = db.query(Invoice).order_by(Invoice.created_at.desc())
    if status:
        q = q.filter(Invoice.status == status.upper())
    return [i.to_dict() for i in q.limit(limit).all()]


@app.get("/invoices/{invoice_id}")
def get_invoice(invoice_id: str, with_ocr: bool = False, db=Depends(get_db)):
    return _get(db, invoice_id).to_dict(with_ocr=with_ocr)


@app.get("/invoices/{invoice_id}/image")
def get_image(invoice_id: str, db=Depends(get_db)):
    return FileResponse(_get(db, invoice_id).image_path, media_type="image/png")


@app.patch("/invoices/{invoice_id}")
def edit(invoice_id: str, body: Edit, db=Depends(get_db)):
    """Human correction. Edited fields get confidence 1.0; checks are re-run."""
    inv = _get(db, invoice_id)
    if inv.status in ("APPROVED", "REJECTED"):
        raise HTTPException(409, f"invoice already {inv.status.lower()}")
    changes = body.model_dump(exclude_unset=True)
    confs = dict(inv.confidences)
    for k, v in changes.items():
        setattr(inv, k, v)
        confs[k] = 1.0
    inv.confidences = confs
    revalidate(db, inv)
    _, inv.reasons = decide({k: getattr(inv, k) for k in config.FIELDS}, inv.confidences,
                            inv.validation, inv.duplicate, inv.anomaly)
    inv.status = "NEEDS_REVIEW"
    db.commit()
    return inv.to_dict()


@app.post("/invoices/{invoice_id}/approve")
def approve(invoice_id: str, force: bool = False, db=Depends(get_db)):
    inv = _get(db, invoice_id)
    if inv.status in ("APPROVED", "REJECTED"):
        raise HTTPException(409, f"invoice already {inv.status.lower()}")
    failed = [r for r in inv.validation if r["status"] == "fail"]
    if (failed or inv.duplicate.get("is_duplicate")) and not force:
        raise HTTPException(409, {"message": "has open problems; fix them or approve with force=true",
                                  "validation_failures": failed, "duplicate": inv.duplicate})
    inv.status, inv.reviewed_at = "APPROVED", datetime.now(timezone.utc)
    db.commit()
    return inv.to_dict()


@app.post("/invoices/{invoice_id}/reject")
def reject(invoice_id: str, db=Depends(get_db)):
    inv = _get(db, invoice_id)
    if inv.status in ("APPROVED", "REJECTED"):
        raise HTTPException(409, f"invoice already {inv.status.lower()}")
    inv.status, inv.reviewed_at = "REJECTED", datetime.now(timezone.utc)
    db.commit()
    return inv.to_dict()


@app.get("/export.csv")
def export_csv(include_auto_ok: bool = True, db=Depends(get_db)):
    statuses = ["APPROVED"] + (["AUTO_OK"] if include_auto_ok else [])
    rows = db.query(Invoice).filter(Invoice.status.in_(statuses)).order_by(Invoice.date).all()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["invoice_id", "status", "vendor", "invoice_number", "date", "subtotal", "tax", "total"])
    for i in rows:
        w.writerow([i.invoice_id, i.status, i.vendor, i.invoice_number, i.date, i.subtotal, i.tax, i.total])
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=invoices.csv"})
