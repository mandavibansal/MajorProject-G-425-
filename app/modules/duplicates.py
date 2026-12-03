"""M5 Duplicate detection: same file, re-scan of the same page, or the same invoice entered twice."""
import hashlib

import cv2
import numpy as np
from rapidfuzz import fuzz

from .parsing import norm_vendor

HASH_SIZE = 16  # 16x16 = 256-bit average hash


def file_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def image_hash(img_gray: np.ndarray) -> str:
    small = cv2.resize(img_gray, (HASH_SIZE, HASH_SIZE), interpolation=cv2.INTER_AREA)
    bits = (small > small.mean()).flatten()
    return "".join("1" if b else "0" for b in bits)


def _hamming(a: str, b: str) -> int:
    return sum(x != y for x, y in zip(a, b)) if len(a) == len(b) else 999


def _same_total(a, b) -> bool:
    return a is not None and b is not None and abs(a - b) < 0.01


def check_duplicate(fields: dict, fhash: str, ihash: str, existing: list[dict]) -> dict:
    """`existing` = dicts of earlier invoices (id, vendor, invoice_number, date, total, file_hash, image_hash)."""
    matches = []
    for e in existing:
        kind, score = None, 0
        if e["file_hash"] == fhash:
            kind, score = "exact_file", 100
        else:
            v = fuzz.token_set_ratio(norm_vendor(fields.get("vendor")), norm_vendor(e.get("vendor")))
            n = fuzz.ratio((fields.get("invoice_number") or "").lower(), (e.get("invoice_number") or "").lower())
            same_total = _same_total(fields.get("total"), e.get("total"))
            if v >= 85 and n >= 90 and fields.get("invoice_number") and same_total:
                kind, score = "same_invoice", int((v + n) / 2)
            elif same_total and v >= 85 and fields.get("date") and fields.get("date") == e.get("date") \
                    and not (fields.get("invoice_number") and e.get("invoice_number")
                             and n < 60):
                kind, score = "same_invoice", int(v)
            elif _hamming(ihash, e["image_hash"]) <= 8 and same_total and (v >= 70 or n >= 80):
                kind, score = "rescan", 100 - _hamming(ihash, e["image_hash"])
        if kind:
            matches.append({"id": e["id"], "invoice_id": e["invoice_id"], "kind": kind, "score": score})
    matches.sort(key=lambda m: -m["score"])
    return {"is_duplicate": bool(matches), "kind": matches[0]["kind"] if matches else None,
            "matches": matches[:5]}
