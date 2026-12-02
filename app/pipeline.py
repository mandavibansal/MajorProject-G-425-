"""Runs M1..M6 on one upload and decides AUTO_OK / NEEDS_REVIEW."""
import uuid
from pathlib import Path

import cv2

from . import config
from .db import Invoice
from .modules import anomaly, duplicates, extract, ocr, preprocess, validate

REQUIRED_FOR_CONF = ["vendor", "invoice_number", "date", "total"]


def decide(fields: dict, confs: dict, validation: list, dup: dict, anom: dict) -> tuple[str, list[str]]:
    reasons = []
    for r in validation:
        if r["status"] == "fail":
            reasons.append(f"validation: {r['message'] or r['rule']}")
    for k in config.FIELDS:
        if fields.get(k) is not None and confs.get(k, 0) < config.CONF_THRESHOLD:
            reasons.append(f"low confidence: {k} ({confs.get(k, 0):.2f})")
    if dup["is_duplicate"]:
        reasons.append(f"possible duplicate ({dup['kind']}) of {dup['matches'][0]['invoice_id']}")
    if anom.get("is_anomaly"):
        reasons.append(f"unusual transaction: {anom['reason']}")
    return ("NEEDS_REVIEW" if reasons else "AUTO_OK"), reasons


def _rows(db, exclude_id=None) -> list[dict]:
    q = db.query(Invoice).filter(Invoice.status != "REJECTED")
    return [{"id": i.id, "invoice_id": i.invoice_id, "vendor": i.vendor, "invoice_number": i.invoice_number,
             "date": i.date, "subtotal": i.subtotal, "tax": i.tax, "total": i.total,
             "file_hash": i.file_hash, "image_hash": i.image_hash}
            for i in q.all() if i.id != exclude_id]


def process_upload(db, data: bytes, filename: str, llm_client=None) -> Invoice:
    suffix = Path(filename).suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".pdf"}:
        raise ValueError("Only JPG, PNG or PDF files are supported")
    invoice_id = f"inv_{uuid.uuid4().hex[:8]}"
    raw_path = config.RAW_DIR / f"{invoice_id}{suffix}"
    raw_path.write_bytes(data)

    pages = preprocess.load_pages(raw_path)                                   # M1
    page_png = config.PAGES_DIR / f"{invoice_id}_p1.png"
    cv2.imwrite(str(page_png), pages[0].original)
    ocr_out = ocr.run_ocr([p.clean for p in pages], invoice_id, str(page_png))  # M2

    ex = extract.extract_fields(ocr_out, llm_client)                          # M3
    confs = {k: v["conf"] for k, v in ex["fields"].items()}
    fields = validate.normalise({k: v["value"] for k, v in ex["fields"].items()})
    validation = validate.validate(fields)                                    # M4

    fhash = duplicates.file_hash(data)
    ihash = duplicates.image_hash(pages[0].clean)
    existing = _rows(db)
    dup = duplicates.check_duplicate(fields, fhash, ihash, existing)          # M5
    anom = anomaly.check_anomaly(fields, existing)                            # M6
    status, reasons = decide(fields, confs, validation, dup, anom)

    inv = Invoice(invoice_id=invoice_id, filename=filename, status=status, **fields,
                  confidences=confs, validation=validation, duplicate=dup, anomaly=anom,
                  reasons=reasons, extraction_method=ex["method"], file_hash=fhash,
                  image_hash=ihash, image_path=str(page_png), ocr_json=ocr_out)
    db.add(inv); db.commit(); db.refresh(inv)
    return inv


def revalidate(db, inv: Invoice) -> Invoice:
    """After a human edit: re-run validation, duplicate and anomaly checks on the new values."""
    fields = validate.normalise({k: getattr(inv, k) for k in config.FIELDS})
    for k, v in fields.items():
        setattr(inv, k, v)
    inv.validation = validate.validate(fields)
    existing = _rows(db, exclude_id=inv.id)
    inv.duplicate = duplicates.check_duplicate(fields, inv.file_hash, inv.image_hash, existing)
    inv.anomaly = anomaly.check_anomaly(fields, existing)
    return inv
