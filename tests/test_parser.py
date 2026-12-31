import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("civic_backend", ROOT / "backend" / "main.py")
backend = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(backend)
FIXTURES = ROOT / "tests" / "fixtures"


def fixture(name):
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_clean_invoice_extracts_expected_fields():
    result = backend.parse_invoice(fixture("01-clean.txt"))
    assert result["vendor"] == "Northstar Office Supplies Ltd"
    assert result["invoice_number"] == "NS-2026-041"
    assert result["invoice_date"] == "12/12/2026"
    assert result["due_date"] == "11/01/2027"
    assert result["total"] == 15340.0
    assert len(result["line_items"]) == 2
    assert result["flags"] == []


def test_missing_invoice_number_is_flagged():
    result = backend.parse_invoice(fixture("02-missing-number.txt"))
    assert result["invoice_number"] is None
    assert any("Invoice number" in flag for flag in result["flags"])


def test_arithmetic_mismatch_is_flagged():
    result = backend.parse_invoice(fixture("03-arithmetic-mismatch.txt"))
    assert result["subtotal"] == 10000.0
    assert result["tax"] == 1800.0
    assert result["total"] == 12000.0
    assert any("does not equal" in flag for flag in result["flags"])


def test_messy_labels_are_supported():
    result = backend.parse_invoice(fixture("04-messy-labels.txt"))
    assert result["vendor"] == "Riverbend Stationers"
    assert result["invoice_number"] == "RB/26-77"
    assert result["invoice_date"] == "2026-12-03"
    assert result["total"] == 2800.0
    assert result["flags"] == []


def test_ambiguous_locale_is_not_silently_treated_as_valid_amount():
    result = backend.parse_invoice(fixture("05-ambiguous-locale.txt"))
    assert result["total"] is None
    assert result["subtotal"] is None
    assert any("Ambiguous numeric locale" in flag for flag in result["flags"])


def test_integrated_homepage_is_served():
    client = TestClient(backend.app)
    response = client.get("/")
    assert response.status_code == 200
    assert "Invoice verification" in response.text


def test_health_endpoint():
    client = TestClient(backend.app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["ok"] is True


def test_verify_rechecks_arithmetic_for_ai_extracted_data(tmp_path, monkeypatch):
    monkeypatch.setattr(backend, "DB_PATH", str(tmp_path / "verify.db"))
    invoice = {
        "vendor": "Example Supplier",
        "invoice_number": "EX-101",
        "invoice_date": "2026-12-31",
        "due_date": None,
        "subtotal": 10000.0,
        "tax": 1800.0,
        "total": 12000.0,
        "line_items": [{"description": "Service", "quantity": 1, "unit_price": 10000, "amount": 10000}],
        "raw_text": "synthetic test",
        "flags": [],
    }
    result = backend.verify(invoice)
    assert result["checks"]["arithmetic_check"] is False
    assert any("Subtotal plus tax" in flag for flag in result["flags"])
