"""M4 Validation: rule checks on the extracted fields. Each rule -> pass | fail | skip."""
from datetime import date
from decimal import Decimal

from .parsing import parse_amount, parse_date

TOL = Decimal("0.02")


def _rule(name, status, msg=""):
    return {"rule": name, "status": status, "message": msg}


def normalise(fields: dict) -> dict:
    """Clean values: ISO date, numeric amounts. Unparseable values are kept as raw text."""
    out = {}
    for k in ("vendor", "invoice_number"):
        v = fields.get(k)
        out[k] = v.strip() if isinstance(v, str) and v.strip() else None
    d = parse_date(fields.get("date")) if fields.get("date") else None
    out["date"] = d.isoformat() if d else (fields.get("date") or None)
    for k in ("subtotal", "tax", "total"):
        a = parse_amount(fields.get(k))
        out[k] = float(a) if a is not None else None
    return out


def validate(f: dict) -> list[dict]:
    r = []
    for k in ("vendor", "invoice_number", "date", "total"):
        r.append(_rule(f"{k}_present", "pass" if f.get(k) not in (None, "") else "fail",
                       "" if f.get(k) not in (None, "") else f"{k} is missing"))

    if f.get("date"):
        d = parse_date(f["date"])
        if d is None:
            r.append(_rule("date_format", "fail", f"'{f['date']}' is not a valid date"))
        elif d > date.today():
            r.append(_rule("date_format", "fail", "date is in the future"))
        elif d.year < 2000:
            r.append(_rule("date_format", "fail", "date is before 2000"))
        else:
            r.append(_rule("date_format", "pass"))
    else:
        r.append(_rule("date_format", "skip", "no date"))

    for k in ("subtotal", "tax", "total"):
        v = f.get(k)
        if v is None:
            continue
        r.append(_rule(f"{k}_positive", "pass" if v >= 0 else "fail",
                       "" if v >= 0 else f"{k} is negative"))

    sub, tax, tot = (parse_amount(f.get(k)) for k in ("subtotal", "tax", "total"))
    if tot is not None and sub is not None:
        t = tax if tax is not None else Decimal(0)
        ok = abs(sub + t - tot) <= TOL
        r.append(_rule("subtotal_plus_tax_equals_total", "pass" if ok else "fail",
                       "" if ok else f"{sub} + {t} = {sub + t}, but total is {tot}"))
    else:
        r.append(_rule("subtotal_plus_tax_equals_total", "skip", "needs subtotal and total"))
    return r
