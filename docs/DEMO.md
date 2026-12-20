# Five-minute hackathon demonstration

## Before presenting

1. Complete setup, download MiniLM and spaCy, verify Tesseract, and wait for Atlas Vector Search Ready.
2. Set Gemini credentials/model. Start one FastAPI worker and Vite on localhost. Confirm Database connected.
3. Keep Swagger open alongside the app. Start with an empty demo library for predictable counts.

## Demonstration

1. **Upload:** drag in `invoice_northstar.pdf`, `resume_maya_bennett.pdf`, `contract_harbor.pdf`, and `scanned_receipt.png`. Explain originals live in GridFS and extraction is local. Watch status progress to Completed.
2. **Deduplicate:** upload the same invoice again, even under another name. Show its existing-document link and the duplicate counter. Four originals remain.
3. **Inspect:** open the invoice. Show native PDF preview, extracted dates, invoice number `INV-2026-1042`, reference `PO-7781`, total `USD 1,250.00`, evidence, page and heuristic confidence. Correct a field and export CSV/JSON.
4. **OCR:** open the scanned receipt; its page method is OCR. Expected total is USD 50.00. The JPG and PDF variants exercise other supported formats; because they are different bytes they are not hash duplicates.
5. **Search:** keyword `payment`; category Invoice; reference `INV-2026`; date range December 2026. Then try semantic `agreements with termination notice`. Allow for Atlas indexing lag.
6. **Chat:** scope to the contract and ask “What are the termination conditions?” Expected evidence: 14 days notice, page 1. Click the cited document/page. Scope to the invoice and ask “When is payment due?” Expected evidence: 2026-12-31 or Net 30 days.
7. **Structured operations:** select Count documents to show four. Select Invoice totals to show USD 1,250.00, provided corrections have not changed it. These answers come from MongoDB, not Gemini.
8. **Resilience:** leave Gemini unset or demonstrate an unavailable response. Search and extraction still work. Show retry after a processing failure and cascade deletion.

Optional: upload `mixed_invoice_receipt.pdf` to demonstrate a native-text first page and a scanned second page. Do this after demonstrating invoice totals: a mixed document can contain conflicting total evidence and will be excluded from unambiguous totals.

All sample names, organizations and transactions are fictional. PDFs and images are actual ingestible files; no records are pre-seeded into the production app. To regenerate, run `backend/.venv/bin/python scripts/generate_samples.py` from the root after dependency installation.
