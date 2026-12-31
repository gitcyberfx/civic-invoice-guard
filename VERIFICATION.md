# Verification log

All examples are synthetic. They are not representative council records and do not establish production accuracy.

| Case | Input | Expected/observed behavior | Human check |
|---|---|---|---|
| 1. Clean invoice | Vendor, invoice ID/date, two pipe-separated items, subtotal 13,000, GST 2,340, total 15,340 | Extracts labelled fields and items; arithmetic passes | Compare all fields and line items to source |
| 2. Duplicate | Register the same vendor + invoice number, then analyze again | Duplicate warning | Aliases, punctuation and alternate IDs may evade exact matching |
| 3. Missing invoice number | Otherwise complete invoice without invoice number | Missing-field warning | Clerk checks document reference and supplier details |
| 4. Arithmetic mismatch | Subtotal 10,000 + tax 1,800 but total 12,000 | Arithmetic warning | Check freight, credits, rounding and tax rules |
| 5. Messy labels | Lowercase labels, `supplier -` and irregular spacing | Common alternate labels recognized; wrapped rows may be missed | Compare with original and correct fields |
| 6. Image-only scan | PDF with image and no text layer | HTTP 422 with OCR-not-configured explanation | OCR is required; do not treat blank extraction as zero |
| 7. Ambiguous locale | `03/04/26`, `1.250,00` | Locale may be misread; must be reviewed | Confirm date convention and decimal separator |

## Automated checks
- Automated tests run through GitHub Actions on every push to `main`.
- `GET /health`: returns `{"ok":true,"service":"Civic Invoice Guard"}`.
- The integrated browser UI is served at `/` by the FastAPI app.
- European-style amount strings such as `1.250,00` are flagged as ambiguous instead of silently accepted as valid amounts.
- Synthetic sample: Northstar Office Supplies Ltd / NS-2026-041; two line items; total 15,340; arithmetic check passed.
- Parser bug fixed: `subtotal` is no longer mistaken for the final `total`.

## Limits of this evidence
The automated tests are unit/API tests, not a claim that seven real PDFs or scans were independently labelled and tested. No image OCR accuracy is claimed. Image-only PDFs are explicitly rejected with a human-readable explanation. A proper council pilot needs redacted representative invoices, a ground-truth set, field-level precision/recall, reviewer agreement and audit of false duplicate results.
