# Phase 27 Implementation Notes

## Changes implemented

### Document processing lifecycle

- Analysis now records a `processing` state before downloading and extracting a document.
- Successful extraction is encrypted before it is committed to the database.
- Processing failures are recorded as `failed` where the database remains available.
- A failed document can be retried by calling the analyze endpoint again.
- Re-analysis of an already processed document uses the encrypted extraction rather than downloading and extracting it again.
- Analysis reads distinguish unprocessed, processing, and failed states.

### Extraction and evidence metadata

- PDF extraction preserves the physical page number for every page, including blank or scanned pages.
- PDF page count now reflects the physical number of pages, not only pages containing selectable text.
- DOCX extraction includes table rows as evidence items as well as paragraphs.
- DOCX evidence is explicitly described as paragraph/table order, not PDF page numbers.
- Scanned PDFs with no selectable text return a clear OCR-not-enabled message.

### Tests added

- Physical PDF page numbering including a blank page.
- DOCX paragraph and table extraction ordering.
- Existing encrypted extraction, keyword evidence, and no-evidence behavior remain covered.

## Important limits

- Keyword matching is not semantic AI question answering.
- OCR is not implemented.
- The processing state is not a distributed job queue. A process crash can leave a record marked `processing`; the current analyze endpoint allows a retry, but no automatic stale-job recovery worker exists.
- Storage and database operations cannot be made fully atomic with the current architecture. Upload rollback remains best-effort and needs separate reconciliation/cleanup work.
- CI tests do not prove live Supabase storage policies, database migrations, deployed secrets, or end-to-end behavior.

## Validation

Run the backend test suite through GitHub Actions after these commits. Do not treat the phase as complete until the workflow succeeds and staging integration tests with synthetic documents have been performed.
