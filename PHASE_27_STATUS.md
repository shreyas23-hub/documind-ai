# Phase 27 Status

**Status: IN PROGRESS**

Phase 27 focuses on making the citizen document workflow safer and more predictable from upload through extraction, analysis, question answering, and deletion.

## Scope

- Define and enforce document lifecycle states.
- Make processing failures explicit and safely retryable.
- Strengthen page-level evidence in document answers.
- Verify owner isolation across document listing, analysis, Q&A, signed links, and deletion.
- Make document deletion consistent across private object storage and database metadata.
- Add automated tests for success, failure, retry, and cross-user access cases.

## Not included

- OCR for scanned PDFs.
- Legal advice or prediction of case outcomes.
- Automatic legal validation of uploaded documents.
- Sending private document text to an external AI provider without a separately reviewed, explicit workflow.
- A claim of production readiness or independent security certification.

## Acceptance criteria

1. Invalid, empty, oversized, and unsupported files are rejected before storage.
2. A processing failure does not leave a document falsely marked as processed.
3. Repeated analysis does not duplicate or corrupt extracted content.
4. Q&A returns only evidence from the selected user's document and includes usable page references where available.
5. A user cannot read, analyze, ask questions about, obtain a signed URL for, or delete another user's document.
6. Storage and metadata deletion failures are surfaced without silently reporting success.
7. Backend tests and frontend production build pass in CI.

See `docs/PHASE_27_CITIZEN_DOCUMENT_WORKFLOW.md` for the implementation plan and validation checklist.
