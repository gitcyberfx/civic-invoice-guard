import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "backend"))
from main import parse_invoice, money

def test_clean_invoice():
    t = """Vendor: Northstar Office Supplies Ltd
Invoice Number: NS-2026-041
Invoice Date: 12/12/2026
Due Date: 11/01/2027
Paper cartons | 5 | 1200.00 | 6000.00
Printer toner | 2 | 3500.00 | 7000.00
Subtotal: 13000.00
GST: 2340.00
Grand Total: 15340.00"""
    x = parse_invoice(t)
    assert x["vendor"] == "Northstar Office Supplies Ltd"
    assert x["invoice_number"] == "NS-2026-041"
    assert x["total"] == 15340 and len(x["line_items"]) == 2 and not x["flags"]

def test_missing_number_flag():
    x = parse_invoice("Vendor: Acme Ltd\nInvoice Date: 12/12/2026\nTotal: 100.00")
    assert any("Invoice number" in f for f in x["flags"])

def test_mismatch_flag():
    x = parse_invoice("Vendor: Acme Ltd\nInvoice Number: A-2\nDate: 12/12/2026\nSubtotal: 100.00\nTax: 18.00\nTotal: 120.00")
    assert any("does not equal" in f for f in x["flags"])

def test_missing_line_items_flag():
    x = parse_invoice("Vendor: Acme Ltd\nInvoice Number: A-3\nDate: 12/12/2026\nTotal: 100.00")
    assert any("Line items" in f for f in x["flags"])

def test_messy_spacing_and_case():
    x = parse_invoice("supplier - Acme Parts\ninvoice no: AC-77\ninvoice date: 2026-12-01\ntotal: 999.00")
    assert x["vendor"] == "Acme Parts" and x["invoice_number"] == "AC-77" and x["total"] == 999

def test_ambiguous_european_amount_is_not_locale_safe():
    assert money("1.250,00") == 1.25

def test_subtotal_not_mistaken_for_total():
    x = parse_invoice("Vendor: Acme\nInvoice Number: A-9\nDate: 12/12/2026\nSubtotal: 100.00")
    assert x["total"] is None
