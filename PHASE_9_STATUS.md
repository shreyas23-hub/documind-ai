# DocuMind AI Phase 9: Legal Research and Retrieval

## Implemented in this phase
- Public legal research API at `/api/v1/legal-research/search` and a basic Next.js page at `/legal-research`.
- Search is restricted to India-jurisdiction legal acts and sections whose act and section are both marked `verified`.
- Optional semantic retrieval using an OpenAI-compatible `/embeddings` endpoint, with lexical fallback when embedding configuration or indexed vectors are absent.
- Admin-only embedding indexing for verified sections. Embeddings are refreshed when source text hash or model name changes.
- Optional `as_of` date filter for section effective dates.
- Human-reviewed legal provision relationship records, with pending/verified/rejected states and submitter cannot self-approve.
- The relationship types are historical reference, amendment, repeal, procedural relation and related. They do not assert that two provisions are equivalent.
- Re-enabled the existing legal assistant router in the FastAPI application; it was present in the Phase 8 source tree but not registered in `main.py`.
- Added explicit AI chat and embedding settings to the backend settings model.

## Database migration
Run `alembic upgrade head` after configuring the database. Migration `0004_legal_research` creates `legal_section_embeddings` and `legal_provision_links`.

## Embedding setup
Set backend-only `AI_API_KEY`, `AI_BASE_URL` and `EMBEDDING_MODEL` in `backend/.env`. The provider must implement an OpenAI-compatible `/embeddings` endpoint and return a fixed-dimensional vector per input. Restart the API, then call the admin-only `POST /api/v1/legal-research/embeddings/index` endpoint with a valid admin bearer token. Do not expose provider keys in frontend environment variables.

The database stores vectors as JSONB for compatibility. Similarity is calculated in application code, which is suitable only for a small prototype corpus. It is not a scalable vector database. A future scale-up should use a managed PostgreSQL `pgvector` extension and validate provider/model dimensions. See the pgvector project documentation: https://github.com/pgvector/pgvector.

## Important limitations
- No legal acts, sections, judgments or cross-reference mappings are preloaded by this phase.
- No case-law database, court judgment ingestion, court API, OCR, multilingual embedding quality validation, or automatic Gazette monitoring is included.
- Semantic search is inactive until a compatible embedding provider is configured and verified sections are indexed. Lexical search remains available without it.
- Historical provision links require human review and official source references. A link is not a claim of identical legal effect.
- `as_of` filtering uses recorded effective dates; it cannot infer missing commencement dates or resolve every savings/transitional clause.
- The search page is a prototype. Admin workflows are API-only; there is no admin review UI.
- The previous legal assistant's generated answer behavior is not independently validated by this phase. It must be tested with known legal questions and trusted source fixtures before real use.
- No live Supabase, PostgreSQL migration, embedding-provider, frontend production build, security, penetration, or legal-professional review was performed in this environment.
