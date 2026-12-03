# DocuMind AI — Phase 12: Document-based Case Preparation

## Added
- Authenticated, owner-scoped `POST /api/v1/documents/{document_id}/case-preparation` endpoint.
- Explicit per-request confirmation before extracted document text is sent to the configured external AI provider.
- Structured extraction for parties, facts, chronology, allegations, responses, evidence, dates, obligations, potential issues, missing information and questions for an advocate.
- Prompt-injection boundary: uploaded document text is treated as untrusted data, never as instructions.
- Exact-quote validation against extracted page text and page attribution when a quote is found.
- Minimal audit event recording that preparation was requested; generated analysis is not persisted.
- Frontend action and rendering in the private document manager.

## API configuration
Set `AI_API_KEY`, `AI_BASE_URL`, and `AI_MODEL` in the backend `.env`. The key remains server-side. The provider receives up to 80,000 characters of extracted document text. The endpoint requires `confirm_external_ai_processing: true` for each request.

## API request
`POST /api/v1/documents/{document_id}/case-preparation`

```json
{"confirm_external_ai_processing": true}
```

## Important limitations
- PDF and DOCX text extraction only; OCR is not included. Existing extraction supports text-based PDFs and DOCX files.
- Only the first 80,000 characters are sent to the model. The response reports truncation.
- Exact quote verification proves only that the quote occurs in extracted text, not that the document is authentic, complete, true, admissible or legally effective.
- No legal issue is automatically matched to statutes or judgments in this phase.
- No AI output is persisted. User documents remain in private storage; extracted text remains encrypted using the existing document encryption setting.
- The AI provider receives document contents after explicit user confirmation. Review provider retention, data location, contractual terms and applicable Indian privacy obligations before using real client material.
- No production security audit, live database migration, provider integration test or frontend production build is claimed.

## Privacy and legal compliance note
MeitY published the Digital Personal Data Protection Rules, 2025 and related implementation materials. Their commencement is phased; determine applicable obligations and dates from the Gazette notifications and corrigenda rather than assuming every provision applies immediately. This project is not certified as DPDP-compliant.

## Setup
From `backend/`:

```bash
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

No database migration was added in Phase 12.
