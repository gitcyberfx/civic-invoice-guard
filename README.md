# Civic Invoice Guard

A human-in-the-loop invoice intake and risk-screening MVP. Upload PDF, image, TXT or CSV invoices to extract vendor, invoice number, date, line items and totals. It flags missing fields, arithmetic inconsistencies and exact duplicate uploads. It never authorizes or initiates payments.

## Run locally

```bash
python -m venv .venv
pip install -r requirements.txt
uvicorn main:app --reload
```

Open http://localhost:8000. Health check: `/health`. For scanned PDFs and images, Tesseract OCR is required; the Dockerfile installs it.

## Render deployment

Deploy as a Docker web service from branch `main`, using the repository Dockerfile. No API keys are required. The app listens on Render's `PORT` (default 10000).

## Checks

- Extracts common invoice fields and simple quantity/amount line rows.
- Compares subtotal + tax against total when all three are found.
- Flags missing fields, missing line items and arithmetic mismatch.
- Detects exact duplicate files by SHA-256.
- Returns `SAFE TO APPROVE` only when basic checks find no warnings; otherwise `HUMAN REVIEW REQUIRED`.

## Limitations

This is a prototype parser, not an accounting system or fraud detector. OCR and regex can misread layouts, currencies, dates, taxes and line items. Duplicate detection is exact-file only. SQLite is local to the container and not durable across replacement/redeploy without a persistent disk. Add durable managed storage and supplier/bank-account verification before production. Verify every result against the original invoice.

## API

- `GET /health`
- `POST /api/invoices` — multipart upload field `file`
