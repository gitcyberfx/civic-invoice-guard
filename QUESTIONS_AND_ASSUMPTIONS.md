# Challenge questions and assumptions

The prototype is designed for a public-sector accounts team that needs reviewable invoice records and deterministic checks before a clerk registers an invoice.

## Open questions for a real council deployment

- Which invoice formats, languages, currencies and tax regimes are in scope?
- Which supplier master data, purchase orders, goods-received records and payment history can be checked?
- What defines a duplicate beyond vendor + invoice number, and how should credit notes be handled?
- What confidence threshold and evidence does a clerk need before accepting an extracted field?
- What retention, encryption, deletion, residency and audit-log rules apply?
- Which ERP/payment system and authentication roles must be integrated?

## Prototype assumptions

- Only selectable-text PDF and plain-text files are supported. Image-only scans are rejected; OCR is not enabled.
- Rules-based extraction is used by default. An optional Gemini structured-extraction adapter can be enabled with a user-supplied `GEMINI_API_KEY`.
- Currency and date locale ambiguities are flagged for human review; the prototype does not perform comprehensive locale normalization.
- Duplicate checking uses normalized vendor + invoice number in a local SQLite register, plus exact file-hash protection during registration.
- Registering an invoice only adds it to the duplicate-check register. It does not approve or pay an invoice.
- The hosted free-tier SQLite database is ephemeral. Do not upload real or confidential supplier records.

## Safety boundary

This application is a demonstration, not a production accounting system or fraud detector. Every extracted field must be checked against the source document by a human clerk.
