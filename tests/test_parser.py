from pathlib import Path

from fastapi.testclient import TestClient

import main

FIXTURES = Path(__file__).parent.parent / "verification" / "fixtures"


def read_fixture(name):
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_clean_invoice_extracts_fields_and_passes_basic_checks():
    result = main.parse_invoice(read_fixture("clean-invoice.txt"))
    assert result["vendor"] == "NORTHSTAR OFFICE SUPPLIES"
    assert result["invoice_number"] == "NS-2026-1042"
    assert result["invoice_date"] == "2026-12-15"
    assert result["subtotal"] == 2500.0
    assert result["tax"] == 450.0
    assert result["total"] == 2950.0
    assert len(result["line_items"]) == 1
    assert result["warnings"] == []
    assert result["decision"] == "BASIC CHECKS PASSED — HUMAN APPROVAL REQUIRED"


def test_missing_invoice_number_requires_review():
    result = main.parse_invoice(read_fixture("missing-number.txt"))
    assert result["invoice_number"] is None
    assert any("invoice_number" in warning for warning in result["warnings"])
    assert result["decision"] == "HUMAN REVIEW REQUIRED"


def test_arithmetic_mismatch_is_detected():
    result = main.parse_invoice(read_fixture("arithmetic-mismatch.txt"))
    assert result["subtotal"] == 10000.0
    assert result["tax"] == 1800.0
    assert result["total"] == 12500.0
    assert any("Arithmetic mismatch" in warning for warning in result["warnings"])
    assert result["decision"] == "HUMAN REVIEW REQUIRED"


def test_invoice_without_line_items_requires_review():
    result = main.parse_invoice(read_fixture("no-line-items.txt"))
    assert result["total"] == 17700.0
    assert result["line_items"] == []
    assert any("No line items" in warning for warning in result["warnings"])


def test_messy_invoice_number_and_total_are_extracted():
    result = main.parse_invoice(read_fixture("messy-layout.txt"))
    assert result["invoice_number"] == "RB/26-0098"
    assert result["invoice_date"] == "18/12/2026"
    assert result["total"] == 14632.0
    assert result["warnings"] == []


def test_upload_detects_exact_duplicate(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", str(tmp_path / "test.sqlite3"))
    client = TestClient(main.app)
    data = read_fixture("clean-invoice.txt").encode()
    first = client.post("/api/invoices", files={"file": ("invoice.txt", data, "text/plain")})
    second = client.post("/api/invoices", files={"file": ("invoice.txt", data, "text/plain")})
    assert first.status_code == 200
    assert first.json()["duplicate"] is False
    assert second.status_code == 200
    assert second.json()["duplicate"] is True
    assert second.json()["decision"] == "HUMAN REVIEW REQUIRED"


def test_unsupported_file_type_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", str(tmp_path / "test.sqlite3"))
    client = TestClient(main.app)
    response = client.post("/api/invoices", files={"file": ("invoice.exe", b"nope", "application/octet-stream")})
    assert response.status_code == 400


def test_health_endpoint():
    client = TestClient(main.app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
