# Phase 27: Citizen Document Workflow Reliability

## Objective

Harden the complete citizen document lifecycle. A user should be able to upload a supported document, process it, inspect an analysis, ask questions grounded in that document, and delete it without exposing another user's data or receiving a misleading success state.

## Existing foundation

The current backend already provides:

- Private Supabase Storage upload using an opaque per-user storage key.
- Database metadata associated with the authenticated owner.
- PDF and DOCX extraction.
- Encrypted persistence of extracted text and page/paragraph metadata.
- Basic document analysis and document question answering.
- Owner-filtered document listing, analysis, Q&A, signed URL creation, and deletion.

These foundations are not yet sufficient to claim end-to-end reliability. The current analysis path performs storage retrieval and extraction synchronously, and its lifecycle, retry behavior, and deletion consistency require stronger tests and explicit contracts.

## Work packages

### 27.1 Lifecycle and processing state

Define a small documented state machine for uploaded, processing, processed, no-text-detected, and failed states. Ensure exceptions do not leave stale or misleading state. Repeated requests must be safe and must not duplicate extracted data.

### 27.2 Evidence-grounded document Q&A

Review the existing extraction and answer functions. Require answers to be supported by the selected document's extracted passages. Preserve page numbers for PDFs and clearly label paragraph/table order for DOCX. If evidence is absent, return the established no-answer fallback rather than inventing content.

### 27.3 Ownership and authorization regression tests

Test that a second authenticated user cannot list, read, analyze, ask questions about, create a signed URL for, or delete the first user's document. Use synthetic documents and mocked storage. Do not use real legal documents or personal data in tests.

### 27.4 Storage and metadata consistency

Review upload rollback and deletion behavior. Do not silently report successful deletion if the private object remains or database metadata remains. Where a distributed two-system operation cannot be atomic, expose a recoverable failure state and document the operational cleanup requirement.

### 27.5 API contract and frontend integration

Align frontend upload, processing, analysis, Q&A, and delete behavior with backend responses. Provide clear loading, empty, unsupported/scanned document, and retry states. Do not imply OCR exists when it does not.

## Security and legal safeguards

- Keep document buckets private.
- Enforce ownership in backend database queries, not only in UI state.
- Never expose storage service-role credentials or encryption keys to the browser.
- Use only synthetic fixtures in automated tests.
- Treat uploaded documents as user-provided content, not verified legal authority.
- Do not send extracted text to an external model unless the user-facing workflow, provider configuration, privacy disclosure, and data handling have been reviewed.
- Do not label generated summaries or answers as legal advice.

## Validation checklist

- [ ] Upload validation tests cover empty, unsupported, malformed, and oversized files.
- [ ] Processing state tests cover success, no text, failure, and retry.
- [ ] Q&A tests prove every returned evidence reference maps to extracted content.
- [ ] Cross-user access tests cover every document endpoint.
- [ ] Storage failure and metadata failure paths are tested.
- [ ] Backend test suite passes.
- [ ] Frontend production build passes.
- [ ] Live staging tests are performed with synthetic documents before enabling real-user workflows.

## Known limitations

OCR for scanned PDFs is not part of this phase. DOCX citations refer to paragraph/table order rather than official page numbers. Automated tests with mocked Supabase do not prove live bucket policies or deployed database migrations. A successful CI run does not replace staging integration tests or an independent security review.
