# Phase 23: Advanced AI Integration

## What this phase implements

- Backend-only Gemini API integration using the Google Generative Language `generateContent` endpoint.
- Optional OpenAI-compatible chat-completions provider.
- Retrieval-augmented answers using verified Indian legal database records and, when explicitly selected, the signed-in user's own analyzed document.
- Source excerpts are treated as untrusted input. Instructions embedded in uploaded documents are not followed.
- Model-generated legal source identifiers are checked against the retrieved source IDs. Fabricated IDs are removed. If no valid source citation remains, the generated explanation is withheld and source excerpts are returned instead.
- Retrieval-only fallback when AI credentials are absent or the provider fails.
- Output language selection and incident-date context.

## Configure Gemini

Set these values in `backend/.env` (never in `NEXT_PUBLIC_*` variables):

```env
AI_PROVIDER=gemini
AI_API_KEY=your_google_ai_studio_api_key
AI_MODEL=your_enabled_gemini_model_name
AI_MAX_OUTPUT_TOKENS=1800
AI_REQUEST_TIMEOUT_SECONDS=45
```

Use the model identifier enabled for your Google AI Studio project. Model availability, quotas, pricing and regional access can change. Do not commit `.env` files. Restart the backend after changing settings.

## Alternative provider

For a provider exposing an OpenAI-compatible chat-completions API:

```env
AI_PROVIDER=openai_compatible
AI_API_KEY=your_provider_key
AI_BASE_URL=https://provider.example/v1
AI_MODEL=provider-model-name
```

## API

`POST /api/v1/legal-assistant/ask` requires an authenticated user. Example request:

```json
{
  "question": "Explain the relevant legal provision for this issue",
  "incident_date": "2025-01-15",
  "language": "English",
  "document_id": null,
  "send_document_to_ai": false
}
```

`document_id` is optional. If supplied, the backend checks ownership and decrypts only that user's extracted document text. The request must also set `send_document_to_ai: true`; the frontend requires a separate consent checkbox before making this request. This is a technical consent gate, not a substitute for checking provider terms or legal authority to share the document.

## Legal data requirements

Only legal acts and sections marked `verified` and within India jurisdiction are retrieved as legal sources. A document uploaded by a user is evidence supplied by that user, not an authoritative statement of law. No legal answer can be generated when retrieval returns no source. The database still needs an independently curated, current and reviewed legal corpus. This phase does not import or verify statutes, amendments or judgments.

## Important limitations

- Retrieval is lexical keyword matching, not a production-grade hybrid/vector reranker. Existing embedding infrastructure is not yet integrated into this answer path.
- Citation validation confirms that an ID was retrieved, not that every sentence is legally correct or truly entailed by the cited excerpt. Human legal review remains necessary.
- A citation can point to a user document; it must not be presented as official legal authority.
- No model output is legal advice, a prediction of case outcome, or a substitute for a qualified Indian advocate.
- No live Gemini API request, billing/quota check, legal accuracy evaluation, privacy audit or penetration test was performed as part of this phase.
- Do not submit confidential client documents until provider data handling, retention, contractual terms and applicable privacy obligations have been reviewed.

## Verification

Run backend tests from `backend/` with the project's dependencies installed:

```bash
pytest -q
python -m compileall -q app tests
```

Tests mock provider responses; they do not incur API charges or establish live provider availability.
