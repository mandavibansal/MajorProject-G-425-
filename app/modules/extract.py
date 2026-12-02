
"""M3 Field extraction from OCR output (no model training).

Primary: an LLM reads the OCR text and returns the six fields as JSON.
Fallback: rules/regex (used when no LLM key is set, the LLM fails,
or it leaves a field empty).

Confidence per field = OCR confidence of the words the value came from.
A value returned by the LLM that cannot be found in the OCR text
is capped low so a human checks it.
"""

import json
import re

import httpx

from .. import config
from .ocr import group_lines, ocr_text
from .parsing import parse_amount, parse_date


CURRENCY = r"[$€£₹]|Rs\.?|INR|USD|EUR|GBP"
AMOUNT = re.compile(r"\d[\d,]*(?:\.\d{1,2})?")

DATE_PATTERNS = [
    r"\b\d{4}[-/.]\d{1,2}[-/.]\d{1,2}\b",
    r"\b\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}\b",
    r"\b\d{1,2}(?:st|nd|rd|th)?[ -](?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?,?[ -]\d{2,4}\b",
    r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.? \d{1,2}(?:st|nd|rd|th)?,? \d{4}\b",
]

EMPTY = {"value": None, "conf": 0.0}


def _mean(xs):
    xs = list(xs)
    return round(sum(xs) / len(xs), 3) if xs else 0.0


def _clean_tok(t: str) -> str:
    return t.strip(" ,;:()[]")


def ground(raw: str, words: list[dict]) -> float:
    """OCR confidence of the words that make up raw; low if not on the page."""

    toks = {
        _clean_tok(t)
        for t in re.split(r"\s+", str(raw))
        if _clean_tok(t)
    }

    toks |= {
        re.sub(CURRENCY, "", t).strip()
        for t in toks
    }

    hits = [
        w["conf"]
        for w in words
        if _clean_tok(w["text"]) in toks
        or re.sub(CURRENCY, "", _clean_tok(w["text"])).strip() in toks
    ]

    if not hits:
        return 0.4

    return _mean(hits)


# ----------------------------------------------------------------
# Rules-based extraction


def _amounts_in_line(line: list[dict], after_idx: int = 0):
    """Return amount-looking words and their OCR confidence."""

    out = []

    for i, w in enumerate(line):
        if i < after_idx:
            continue

        t = re.sub(CURRENCY, "", w["text"]).strip(" :")

        # Correct OCR confusion such as 2537:98 -> 2537.98
        t = re.sub(r"(?<=\d):(?=\d)", ".", t)

        if not t or t.endswith("%") or not AMOUNT.fullmatch(t):
            continue

        if i + 1 < len(line) and line[i + 1]["text"].startswith("%"):
            continue

        if "." not in t and len(t) > 7:
            continue

        out.append((t, w["conf"]))

    return out


def _line_text(line):
    return " ".join(w["text"] for w in line)


def _find_amount(lines, key_re, exclude_re=None, take="last", sum_all=False):
    found = []

    for line in lines:
        txt = _line_text(line)

        if not re.search(key_re, txt, re.I):
            continue

        if exclude_re and re.search(exclude_re, txt, re.I):
            continue

        amounts = _amounts_in_line(line)

        if amounts:
            found.append(amounts[-1])

    if not found:
        return dict(EMPTY)

    if sum_all:
        total = sum(parse_amount(v) for v, _ in found)

        return {
            "value": f"{total:.2f}",
            "conf": _mean(c for _, c in found),
        }

    v, c = found[-1] if take == "last" else found[0]

    return {
        "value": v,
        "conf": c,
    }


def extract_rules(ocr: dict) -> dict:
    words = ocr["words"]
    lines = group_lines(words)

    res = {}

    # Vendor: first readable line that is not a title or date.
    res["vendor"] = dict(EMPTY)

    skip = re.compile(
        r"^(tax\s+)?(invoice|receipt|bill|statement|cash memo)\b"
        r"|^page\b|\d{2}[/-]\d{2}",
        re.I,
    )

    for line in lines[:8]:
        txt = _line_text(line)

        if len(re.findall(r"[A-Za-z]", txt)) >= 3 and not skip.search(txt):
            res["vendor"] = {
                "value": txt,
                "conf": _mean(w["conf"] for w in line),
            }
            break

    # Invoice number.
    res["invoice_number"] = dict(EMPTY)

    pat = re.compile(
        r"(?:invoice|inv|bill|receipt|ref)\b.*?"
        r"\b([A-Z]{2,}[-/]?\d{2,}|\d[A-Z0-9/-]{2,})",
        re.I,
    )

    for line in lines:
        for m in pat.finditer(_line_text(line)):
            cand = m.group(1)

            if cand and re.search(r"\d", cand):
                res["invoice_number"] = {
                    "value": cand,
                    "conf": ground(cand, line),
                }
                break

        if res["invoice_number"]["value"]:
            break

    # Date: prefer a line that says "date" but not "due".
    best = None

    for pri, keep in (
        (0, lambda t: re.search(r"date", t, re.I) and not re.search(r"due", t, re.I)),
        (1, lambda t: not re.search(r"due", t, re.I)),
        (2, lambda t: True),
    ):
        for line in lines:
            txt = _line_text(line)

            if not keep(txt):
                continue

            for p in DATE_PATTERNS:
                m = re.search(p, txt, re.I)

                if m and parse_date(m.group(0)):
                    best = (m.group(0), ground(m.group(0), line))
                    break

            if best:
                break

        if best:
            break

    res["date"] = (
        {"value": best[0], "conf": best[1]}
        if best
        else dict(EMPTY)
    )

    # Money fields.
    grand = _find_amount(
        lines,
        r"grand\s*total|total\s*due|amount\s*due|balance\s*due|total\s*payable|net\s*payable",
    )

    plain = _find_amount(
        lines,
        r"\btotal\b",
        exclude_re=r"sub\s*-?\s*total|total\s*tax|tax\s*total",
    )

    res["total"] = grand if grand["value"] else plain

    res["subtotal"] = _find_amount(
        lines,
        r"sub\s*-?\s*total|net\s*amount|taxable\s*(value|amount)",
    )

    res["tax"] = _find_amount(
        lines,
        r"\b(tax|vat|gst|igst|cgst|sgst)\b",
        exclude_re=r"sub\s*-?\s*total|total|invoice\s*no",
        sum_all=True,
    )

    if not res["tax"]["value"]:
        res["tax"] = _find_amount(
            lines,
            r"total\s*tax|tax\s*total",
        )

    return res


# ----------------------------------------------------------------
# LLM extraction


PROMPT = """You read OCR text of an invoice or receipt.
Return ONLY a JSON object with these keys:
vendor, invoice_number, date, subtotal, tax, total.

Rules:
- Copy each value EXACTLY as printed in the text.
- Do not reformat dates or numbers.
- Do not include currency symbols.
- Vendor = the company that issued the invoice.
- Tax = total tax amount (a number, not the rate).
- Use null when a value is not present.
- Do not guess.

OCR text:
"""


def _call_llm(text: str, client: httpx.Client | None = None) -> dict:
    c = client or httpx.Client(timeout=60)

    r = c.post(
        f"{config.LLM_BASE_URL}/chat/completions",
        headers={
            "Authorization": f"Bearer {config.LLM_API_KEY}"
        },
        json={
            "model": config.LLM_MODEL,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "user",
                    "content": PROMPT + text,
                }
            ],
        },
    )

    r.raise_for_status()

    content = r.json()["choices"][0]["message"]["content"]

    content = re.sub(
        r"^```(?:json)?|```$",
        "",
        content.strip(),
        flags=re.M,
    ).strip()

    return json.loads(content)


def extract_llm(ocr: dict, client: httpx.Client | None = None) -> dict:
    data = _call_llm(ocr_text(ocr), client)

    res = {}

    for f in config.FIELDS:
        v = data.get(f)

        if v in (None, "", "null"):
            res[f] = dict(EMPTY)
        else:
            res[f] = {
                "value": str(v).strip(),
                "conf": ground(str(v), ocr["words"]),
            }

    return res


def extract_fields(ocr: dict, client: httpx.Client | None = None) -> dict:
    """Return extracted fields and the method used."""

    rules = extract_rules(ocr)

    if not config.LLM_API_KEY and client is None:
        return {
            "fields": rules,
            "method": "rules",
        }

    try:
        llm = extract_llm(ocr, client)

    except Exception as e:
        return {
            "fields": rules,
            "method": "rules",
            "llm_error": f"{type(e).__name__}: {e}"[:200],
        }

    filled = False

    for f in config.FIELDS:
        if not llm[f]["value"] and rules[f]["value"]:
            llm[f] = rules[f]
            filled = True

    return {
        "fields": llm,
        "method": "llm+rules" if filled else "llm",
    }
