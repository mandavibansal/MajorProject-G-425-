"""M6 Anomaly detection: flag unusual transactions for review. Never rejects anything.

With enough history (>= MIN_HISTORY) an Isolation Forest scores the invoice; with less,
a simple per-vendor / global robust rule is used so the system works from day one.
"""
import math
from statistics import median

import numpy as np
from sklearn.ensemble import IsolationForest

from .. import config
from .parsing import norm_vendor


def _features(rec: dict, vendor_hist: dict) -> list[float]:
    total = rec.get("total") or 0.0
    sub, tax = rec.get("subtotal"), rec.get("tax")
    rate = (tax / sub) if (sub and tax is not None and sub > 0) else 0.0
    hist = vendor_hist.get(norm_vendor(rec.get("vendor")), [])
    ratio = (total / median(hist)) if hist and median(hist) > 0 else 1.0
    return [math.log1p(max(total, 0)), rate, math.log(max(ratio, 1e-3)), float(len(hist) == 0)]


def _vendor_history(rows: list[dict]) -> dict:
    h: dict[str, list[float]] = {}
    for r in rows:
        if r.get("total") is not None:
            h.setdefault(norm_vendor(r.get("vendor")), []).append(r["total"])
    return h


def check_anomaly(rec: dict, history: list[dict]) -> dict:
    """`history` = earlier invoices as dicts (vendor, total, subtotal, tax)."""
    total = rec.get("total")
    if total is None:
        return {"is_anomaly": False, "method": "none", "reason": "no total to assess"}
    hist = [r for r in history if r.get("total") is not None]
    vh = _vendor_history(hist)

    if len(hist) >= config.MIN_HISTORY_FOR_IFOREST:
        # features for each past invoice use history excluding itself (approximated by vendor totals)
        X = np.array([_features(r, vh) for r in hist])
        model = IsolationForest(n_estimators=200, contamination="auto", random_state=42).fit(X)
        x = np.array([_features(rec, vh)])
        score = float(model.decision_function(x)[0])
        flagged = bool(model.predict(x)[0] == -1)
        return {"is_anomaly": flagged, "method": "isolation_forest", "score": round(score, 4),
                "reason": "unusual compared with past invoices" if flagged else ""}

    # small history: robust rules
    same = vh.get(norm_vendor(rec.get("vendor")), [])
    base = same if len(same) >= 3 else [r["total"] for r in hist]
    if len(base) >= 3:
        med = median(base)
        mad = median(abs(b - med) for b in base) or max(med * 0.1, 1.0)
        z = abs(total - med) / (1.4826 * mad)
        if z > 6 and (total > 3 * med or total < med / 3):
            return {"is_anomaly": True, "method": "robust_rule", "score": round(z, 2),
                    "reason": f"total {total:.2f} is far from the usual {med:.2f}"}
    return {"is_anomaly": False, "method": "robust_rule" if len(base) >= 3 else "insufficient_history",
            "reason": ""}
