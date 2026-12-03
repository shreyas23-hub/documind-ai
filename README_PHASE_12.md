# DocuMind AI Phase 12

Phase 12 adds private-document case preparation to the Phase 11 project.

## What it does
1. Upload and process a PDF or DOCX using the existing private-storage and encrypted-extraction workflow.
2. Open Documents and choose **Prepare case**.
3. Confirm that extracted text may be sent to the AI provider configured by the service operator.
4. Review a structured preparation containing parties, key facts, timeline, allegations, responses, evidence, dates, obligations, potential issues, missing information and questions for an advocate.
5. Inspect exact-quote matches and page numbers against extracted text.

## Run backend

```bash
cd backend
cp .env.example .env
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Configure the existing Supabase and PostgreSQL settings, `DOCUMENT_TEXT_ENCRYPTION_KEY`, and the server-side `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL` values. Do not put provider secrets in `NEXT_PUBLIC_*` variables.

## Run frontend

```bash
cd frontend
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_BASE_URL` and the Supabase browser settings in the frontend environment file.

## Security and legal limits

The endpoint verifies document ownership before reading extracted content. It requires explicit confirmation on each request before sending text to the configured provider. Analysis is not stored; only a minimal audit event is recorded. The first 80,000 extracted characters are sent. OCR is not included. Quotes are marked verified only if they occur verbatim in extracted page text. This does not verify authenticity, truth, completeness, admissibility or legal meaning. Do not use confidential client documents until the provider's data retention, training, region, contractual protections and applicable legal requirements have been assessed.

This is a development feature, not a legal service or production security certification.
