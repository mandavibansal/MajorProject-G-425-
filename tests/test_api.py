import io
import json

import httpx
import pytest

from app import config
from app.modules import extract


def up(client, path, name=None):
    with open(path, "rb") as f:
        return client.post("/invoices", files={"file": (name or path.name, f.read())})


def test_clean_invoice_auto_ok(client, make):
    p, info = make()
    r = up(client, p); assert r.status_code == 201
    d = r.json()
    assert d["status"] == "AUTO_OK", d["reasons"]
    assert (d["vendor"], d["invoice_number"], d["date"]) == ("Acme Supplies Ltd", "INV-2001", "2025-03-10")
    assert d["total"] == info["total"] and d["tax"] == info["tax"] and d["subtotal"] == info["subtotal"]
    assert all(c >= 0.8 for c in d["confidences"].values())
    assert client.get(f"/invoices/{d['invoice_id']}/image").status_code == 200


def test_second_layout(client, make):
    p, info = make(layout="b", number="B-77", vendor="Blue Harbor Traders")
    d = up(client, p).json()
    assert d["invoice_number"] == "B-77" and d["total"] == info["total"], d


def test_validation_failure_goes_to_review(client, make):
    p, _ = make(total_override=999.0)
    d = up(client, p).json()
    assert d["status"] == "NEEDS_REVIEW"
    assert any(r["rule"] == "subtotal_plus_tax_equals_total" and r["status"] == "fail" for r in d["validation"])
    assert client.post(f"/invoices/{d['invoice_id']}/approve").status_code == 409  # needs force or a fix


def test_exact_duplicate(client, make):
    p, _ = make()
    first = up(client, p).json()
    second = up(client, p).json()
    assert second["status"] == "NEEDS_REVIEW"
    assert second["duplicate"]["kind"] == "exact_file"
    assert second["duplicate"]["matches"][0]["invoice_id"] == first["invoice_id"]


def test_rescan_detected(client, make, tmp_path):
    p1, _ = make("orig.png")
    up(client, p1)
    p2, _ = make("scan.png", rotate=1.5, noise=True)  # same content, different file
    d = up(client, p2).json()
    assert d["duplicate"]["is_duplicate"], d
    assert d["status"] == "NEEDS_REVIEW"


def test_different_invoice_not_duplicate(client, make):
    up(client, make("a.png")[0])
    d = up(client, make("b.png", vendor="Green Leaf Foods", number="GL-9", date="02 Apr 2025")[0]).json()
    assert not d["duplicate"]["is_duplicate"]


def test_anomaly_flagged(client, make):
    for i in range(4):
        up(client, make(f"h{i}.png", number=f"INV-30{i}", date=f"0{i+1} Feb 2025")[0])
    big = make("big.png", number="INV-399", date="20 Feb 2025", items=(("Server", 40, 900.0),))[0]
    d = up(client, big).json()
    assert d["anomaly"]["is_anomaly"], d["anomaly"]
    assert d["status"] == "NEEDS_REVIEW"


def test_edit_approve_export(client, make):
    p, _ = make(total_override=999.0)
    d = up(client, p).json(); iid = d["invoice_id"]
    r = client.patch(f"/invoices/{iid}", json={"total": d["subtotal"] + d["tax"]})
    assert r.status_code == 200
    e = r.json()
    assert e["confidences"]["total"] == 1.0
    assert all(v["status"] != "fail" for v in e["validation"])
    a = client.post(f"/invoices/{iid}/approve"); assert a.status_code == 200
    assert a.json()["status"] == "APPROVED"
    assert client.patch(f"/invoices/{iid}", json={"total": 1}).status_code == 409
    csv_text = client.get("/export.csv").text
    assert iid in csv_text and "APPROVED" in csv_text


def test_reject_excluded_from_export(client, make):
    d = up(client, make()[0]).json()
    client.post(f"/invoices/{d['invoice_id']}/reject")
    assert d["invoice_id"] not in client.get("/export.csv").text


def test_pdf_upload(client, make, tmp_path):
    from PIL import Image
    p, info = make()
    pdf = tmp_path / "x.pdf"
    Image.open(p).convert("RGB").save(pdf, "PDF", resolution=150)
    d = up(client, pdf).json()
    assert d["total"] == info["total"], d


def test_bad_file_type(client, tmp_path):
    f = tmp_path / "x.txt"; f.write_text("hi")
    assert up(client, f).status_code == 422


def _llm_client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_llm_extraction_path(make):
    from app.modules import ocr, preprocess
    p, info = make(layout="b")
    pages = preprocess.load_pages(p)
    o = ocr.run_ocr([x.clean for x in pages], "t", str(p))
    sent = {}
    def handler(req):
        sent["body"] = json.loads(req.content)
        content = json.dumps({"vendor": "Acme Supplies Ltd", "invoice_number": "INV-2001", "date": "10 Mar 2025",
                              "subtotal": f"{info['subtotal']:.2f}", "tax": f"{info['tax']:.2f}",
                              "total": "12345.00"})  # a value that is NOT on the page
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})
    res = extract.extract_fields(o, _llm_client(handler))
    assert res["method"] == "llm" and "OCR text" in sent["body"]["messages"][0]["content"]
    assert res["fields"]["vendor"]["conf"] > 0.8
    assert res["fields"]["total"]["conf"] < config.CONF_THRESHOLD  # hallucinated value -> human review


def test_llm_failure_falls_back_to_rules(make):
    from app.modules import ocr, preprocess
    p, info = make()
    o = ocr.run_ocr([x.clean for x in preprocess.load_pages(p)], "t", str(p))
    res = extract.extract_fields(o, _llm_client(lambda req: httpx.Response(500)))
    assert res["method"] == "rules" and "llm_error" in res
    assert res["fields"]["invoice_number"]["value"] == "INV-2001"
