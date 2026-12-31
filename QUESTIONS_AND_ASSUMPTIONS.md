# Questions & Assumptions

## Assumptions

1. Uploads: PDF, PNG, JPG/JPEG, TXT and CSV, maximum 12 MB.
2. Workflow: upload → extract → flag → human review; no payment execution.
3. Common labels such as Invoice Number, Invoice Date, Subtotal, Tax/GST/VAT and Total are used for deterministic extraction.
4. Missing fields, missing line-item table, arithmetic mismatch or exact duplicate upload require human review.
5. `SAFE TO APPROVE` means only that implemented screening checks found no warning. It is not legal, accounting or payment approval.
6. No external AI provider or API key is required; OCR uses Tesseract.

## Production questions

- Which countries, languages and invoice formats must be supported?
- Should supplier master data and purchase-order matching be integrated?
- Should duplicate detection include same vendor + invoice number + amount across differently scanned files?
- What retention, encryption, access-control and audit-log policies apply?
- Should the system support multi-page line-item reconciliation, credit notes and multiple tax rates?
- Which accounting/ERP system should receive reviewed invoices?

## Safety boundary

The app does not initiate transfers, approve payments or alter bank details. Verify every extracted value against the original invoice.
