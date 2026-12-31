# Verification log

Five deliberately varied text invoices are included as reproducible parser fixtures. Expected outcomes are review-oriented; extraction is heuristic and must be checked against source text.

| Fixture | Scenario | Expected outcome |
|---|---|---|
| clean-invoice.txt | Complete fields and arithmetic match | Safe to approve (basic checks only) |
| missing-number.txt | Missing invoice number | Human review required |
| arithmetic-mismatch.txt | Subtotal + tax differs from total | Human review required |
| no-line-items.txt | Summary-only invoice | Human review required |
| messy-layout.txt | Irregular labels and spacing | Human review required |

## Manual verification

1. Start the app and upload each fixture.
2. Confirm vendor, invoice number/date and total extraction where clearly present.
3. Confirm missing fields, missing line items and arithmetic mismatch create warnings.
4. Upload `clean-invoice.txt` twice; the second upload must be flagged as an exact duplicate.
5. Open `/health` and confirm it returns `{"status":"ok","service":"civic-invoice-guard"}`.

This is a reproducible smoke-test plan, not a claim that tests have been run in the hosted environment.
