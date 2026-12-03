# DocuMind AI Phase 11: AI-powered judgment analysis

## Delivered
- Added authenticated endpoint `POST /api/v1/judgment-analysis/{judgment_id}/analyze`.
- Endpoint only loads judgments already marked `verified` in the Phase 10 case-law collection.
- Added AI-provider integration using the configured OpenAI-compatible chat-completions endpoint and `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL`.
- Produces structured reading aid: overview, material facts, legal issues, party arguments, court reasoning, holding, disposition, cited cases, statutory references and limitations.
- Evidence quote fields are checked against exact substrings of the stored judgment text. Non-matching quotes are explicitly marked unverified.
- Returns judgment citation, original source URL, source reference and stored SHA-256 digest with the analysis.
- No database migration. Analysis is returned per request and is not persisted.

## Setup
Add to backend `.env`:

```env
AI_API_KEY=your_provider_key
AI_BASE_URL=https://your-provider.example/v1
AI_MODEL=your-chat-model
```

The provider must support an OpenAI-compatible `POST /chat/completions` endpoint. Keep keys only on the backend. Restart the API after setting values.

## API
`POST /api/v1/judgment-analysis/{judgment_id}/analyze`

Requires a valid Supabase bearer token. Only verified judgments can be analyzed. The request sends the public judgment text stored in the platform to the configured AI provider. Do not use this endpoint for confidential uploaded case files.

## Limitations and safety
- Model input is capped at 100,000 characters; longer judgments are truncated. The response reports this.
- This is not exhaustive legal analysis, a legal opinion, a precedent-status checker, or legal advice.
- Exact quote matching verifies only that the quoted characters occur in the stored text. It does not verify interpretation, speaker attribution, legal significance, or that the source text is authentic/current.
- AI may omit, misclassify or misunderstand arguments, findings and citations. A human must verify every point against the complete official judgment.
- No automatic court-site scraping, judgment ingestion, citation graph, appeal history or good-law status detection is included.
- No AI provider credentials, live provider calls, live database, Supabase auth, frontend build or deployment were tested.
