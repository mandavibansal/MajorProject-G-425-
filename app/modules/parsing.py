"""Small helpers shared by extraction, validation and storage."""
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from .. import config

_DATE_FORMATS_DAY = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y",
                     "%d %b %Y", "%d %B %Y", "%d-%b-%Y", "%b %d, %Y", "%B %d, %Y", "%b %d %Y",
                     "%m/%d/%Y", "%m-%d-%Y"]
_DATE_FORMATS_MONTH = ["%Y-%m-%d", "%m/%d/%Y", "%m-%d-%Y", "%m/%d/%y", "%d %b %Y", "%d %B %Y",
                       "%d-%b-%Y", "%b %d, %Y", "%B %d, %Y", "%b %d %Y",
                       "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"]


def parse_date(s: str | None) -> date | None:
    if not s:
        return None
    s = re.sub(r"\s+", " ", s.strip().replace(",", ", ").replace(",  ", ", ")).strip(" .:")
    s = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", s)
    fmts = _DATE_FORMATS_DAY if config.DATE_DAYFIRST else _DATE_FORMATS_MONTH
    for f in fmts:
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


def parse_amount(s) -> Decimal | None:
    if s is None or s == "":
        return None
    if isinstance(s, (int, float, Decimal)):
        return Decimal(str(s))
    t = re.sub(r"(?i)\b(rs|inr|usd|eur|gbp)\b\.?", "", str(s))
    t = re.sub(r"[^\d.,\-]", "", t).strip(".,")
    if not re.search(r"\d", t):
        return None
    if "," in t and "." in t:
        t = t.replace(",", "") if t.rfind(".") > t.rfind(",") else t.replace(".", "").replace(",", ".")
    elif "," in t:  # "1,234" thousands, or "12,50" decimal comma
        t = t.replace(",", "") if re.fullmatch(r"-?\d{1,3}(,\d{3})+", t) else t.replace(",", ".")
    try:
        return Decimal(t)
    except InvalidOperation:
        return None


def norm_vendor(s: str | None) -> str:
    s = (s or "").lower()
    s = re.sub(r"\b(pvt|ltd|llc|inc|co|corp|limited|private|company)\b\.?", "", s)
    return re.sub(r"[^a-z0-9 ]", "", s).strip()
