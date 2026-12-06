# Phase 27 Status

**Status: IMPLEMENTED IN CODE, CI VALIDATION PENDING**

Phase 27 hardens the citizen document workflow from upload through extraction, analysis, question answering, and deletion.

## Implemented in this phase

- Explicit `processing`, `processed`, `no_text_detected`, and `failed` lifecycle states in the analysis flow.
- Retry path for failed or interrupted document processing.
- Reuse of encrypted extracted text for repeat analysis.
- More accurate physical PDF page references, including blank pages.
- DOCX evidence now includes paragraphs and table rows with a stable sequence.
- Clear messaging for scanned PDFs because OCR is not enabled.
- Additional automated tests for PDF page mapping and DOCX table extraction.

## Still outstanding

- Full cross-user API tests for upload, listing, analysis, Q&A, signed URLs, and deletion.
- Storage/database reconciliation and reliable cleanup after partial failures.
- Automatic stale-processing recovery.
- Staging integration tests against the actual private Supabase bucket.
- OCR for scanned PDFs.

## Acceptance criteria

1. Invalid, empty, oversized, and unsupported files are rejected before storage.
2. Processing failures do not falsely report success.
3. Repeated analysis does not duplicate extracted content.
4. Q&A returns only evidence from the selected user's document and provides page/sequence references.
5. A user cannot access another user's document.
6. Storage and metadata failures are surfaced and recoverable.
7. Backend tests and frontend production build pass in CI.

See:
- `docs/PHASE_27_CITIZEN_DOCUMENT_WORKFLOW.md`
- `docs/PHASE_27_IMPLEMENTATION_NOTES.md`
