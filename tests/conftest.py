import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATA_DIR"] = _tmp
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["LLM_API_KEY"] = ""

import pytest
from fastapi.testclient import TestClient

from app.db import Base


@pytest.fixture()
def client():
    from app.main import app, engine
    Base.metadata.drop_all(engine); Base.metadata.create_all(engine)
    return TestClient(app)


@pytest.fixture()
def make(tmp_path):
    from scripts.make_samples import make_invoice
    def _make(name="a.png", vendor="Acme Supplies Ltd", number="INV-2001", date="10 Mar 2025",
              items=((("Widget", 2, 40.0)), ("Gadget", 1, 99.99)), **kw):
        p = tmp_path / name
        info = make_invoice(p, vendor, number, date, list(items), **kw)
        return p, info
    return _make
