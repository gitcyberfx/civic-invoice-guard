import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "backend"))
from fastapi.testclient import TestClient
import main

client = TestClient(main.app)

def test_health():
    assert client.get("/health").json()["ok"] is True

def test_register_then_duplicate_is_flagged(tmp_path):
    main.DB_PATH = str(tmp_path / "test.db")
    payload = {"vendor":"Northstar Office Supplies Ltd","invoice_number":"NS-2026-041",
        "invoice_date":"12/12/2026","due_date":"11/01/2027","total":15340,"file_hash":"abc123"}
    assert client.post("/api/invoices/register", json=payload).status_code == 200
    sample = b"Vendor: Northstar Office Supplies Ltd\\nInvoice Number: NS-2026-041\\nInvoice Date: 12/12/2026\\nTotal: 15340.00"
    result = client.post("/api/invoices/analyze", files={"file":("same-vendor.txt", sample, "text/plain")})
    assert result.status_code == 200
    assert result.json()["verification"]["duplicate"] is True
