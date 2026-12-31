# Civic Invoice Guard: Mohammed Sohaib Khan

## The problem, in my words
A public-sector accounts team needs to turn supplier invoices into structured records without allowing an extraction error or duplicate invoice to become a duplicate payment. The important output is not just OCR text: it is a reviewable record with clear uncertainty and deterministic checks.

## Questions I asked (and the answers), and questions I'd still ask
No council stakeholder was available during this prototype, so these remain open questions:
1. Which invoice formats, languages, currencies and tax regimes are in scope?
2. Are scans common, and what scan quality, rotation and handwriting should be expected?
3. What supplier master data, purchase orders, goods-received records and payment history can be checked?
4. What defines a duplicate: vendor + invoice number, amount/date, file hash, or fuzzy similarity? How are credit notes and corrected invoices handled?
5. What confidence threshold and evidence does a clerk need before accepting a field?
6. Where may documents be processed and stored? What are retention, deletion, encryption, residency and audit-log requirements?
7. Which payment/ERP system must receive approved records, and what authentication/roles are required?
8. What throughput, file-size, uptime, accessibility and response-time targets apply?
9. Who can correct, approve, override or release a payment, and must overrides be reason-coded?
10. What are the council's rules for VAT/GST arithmetic, rounding, PO matching and split invoices?

## Assumptions I made
- This is a prototype using synthetic/demo invoices, not a production payment system.
- Only selectable-text PDF and plain-text files are supported. Image-only scans are rejected with a clear explanation; OCR is a planned next step.
- Currency is retained as displayed but numeric parsing currently strips common currency symbols and commas. Multi-currency normalization is not implemented.
- Duplicate check uses normalized vendor + invoice number among invoices registered in this local SQLite database. It is not a council-wide or fuzzy duplicate service.
- Extracted fields are editable before registration. Registration only adds a record to the duplicate-check register; it does not approve or pay an invoice.
- Rules-based extraction is deliberately conservative. Missing or ambiguous data must be reviewed by a human.
- No real supplier documents should be uploaded to this demo.

## What I built and how to run it
A small FastAPI service extracts selectable text from PDFs with PyMuPDF, parses common invoice labels, checks required fields and arithmetic when subtotal/tax are present, and checks the local register for duplicate vendor + invoice-number pairs. A lightweight responsive browser UI displays editable fields, line items, warnings and source text.

### Run locally
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```
Open `frontend/index.html` in a browser. The default API is `http://localhost:8000`. The UI's sample invoice button creates a synthetic text invoice for a quick demonstration. The hosted deployment serves this same frontend at the API root, so no separate static-site deployment is required.

### API
- `GET /health`
- `POST /api/invoices/analyze` (multipart `file`)
- `POST /api/invoices/register` (JSON)
- `GET /api/invoices`

## How I checked it works
See [VERIFICATION.md](VERIFICATION.md). The automated test suite currently passes **9 tests**. The verification log distinguishes automated checks from manual review and documents the parser's known limitations.

## How I used AI tools
AI assistance was used to scaffold and review the implementation and documentation. The submitted code was inspected and tested; no AI output is treated as authoritative invoice truth. An optional Gemini structured-extraction adapter can be enabled by setting `GEMINI_API_KEY`; without the key, deterministic rules-based extraction is used. This adapter is not enabled by default because the council's privacy, residency and procurement requirements are unknown. Arithmetic and duplicate checks remain deterministic.

## What I'd do next with more time
- Add OCR for image-only scans with page-level field provenance and confidence.
- Evaluate LLM extraction against a redacted, independently labelled invoice set.
- Add supplier master/PO matching, fuzzy duplicate detection, credit-note handling and explainable match evidence.
- Add authentication, role-based access, encrypted object storage, audit logs, retention/deletion controls and malware scanning.
- Add multi-currency/tax rules, robust locale-aware dates and line-item reconciliation.
- Add a human-review queue and accessibility/usability testing with clerks.
- Deploy with persistent encrypted storage and council-approved data-processing terms.

## Demo
Live demo: https://civic-invoice-guard.onrender.com. Choose **Load sample**, then **Analyze invoice**. For local use, start the API, open `frontend/index.html`, choose **Load sample**, then **Analyze invoice**.

## Deployment notes
The deployed Render web service builds from the repository-root `Dockerfile`. FastAPI serves both the API and `frontend/index.html` from the same origin, so the hosted demo does not need a separate static-site deployment or manual API URL configuration. The `render.yaml` file documents the service configuration. The current free-tier SQLite database is stored on ephemeral disk and may be reset when the service restarts or redeploys; use persistent storage and a managed database before any real use.
