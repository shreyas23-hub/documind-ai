# DocuMind AI

India-focused legal information and document intelligence prototype. The project separates citizen-facing general legal information from advocate-oriented research workflows. It is not a law firm or a substitute for an advocate.

## Phase status
See `PHASE_2_STATUS.md` through `PHASE_10_STATUS.md`. Phase 9 adds legal research retrieval, optional semantic embeddings, and human-reviewed provision links. Phase 10 adds a curated case-law register with independent verification and citation metadata.

## Requirements
- Python 3.11 or newer
- PostgreSQL with a Supabase project for authentication and private document storage
- Node.js 20 or newer for the Next.js frontend
- An OpenAI-compatible chat/embedding provider is optional. Keep credentials on the backend only.

## Backend setup
1. Open `backend`.
2. Create a virtual environment and install dependencies:
   `python -m venv .venv`
   Activate it, then run `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and fill in the PostgreSQL and Supabase settings.
4. Run migrations: `alembic upgrade head`.
5. Start the API: `uvicorn app.main:app --host 0.0.0.0 --port 8000`.

## Frontend setup
1. Open `frontend`.
2. Run `npm install`.
3. Copy `.env.example` to `.env.local` and set the public Supabase URL/key and `NEXT_PUBLIC_API_BASE_URL`.
4. Run `npm run dev` and open the local development URL.

## Phase 9 semantic search
Semantic retrieval is optional. Configure `AI_API_KEY`, `AI_BASE_URL` and `EMBEDDING_MODEL` in the backend `.env`. Sign in with an administrator account and call `POST /api/v1/legal-research/embeddings/index` with the bearer token. Search is still available using lexical matching when semantic configuration is absent.

Vectors are currently stored as JSONB and compared in application code. This is a prototype approach for small corpora, not a production-scale vector index. See `PHASE_9_STATUS.md` for limitations.

## Legal and security limitations
- The database starts empty. Do not assume any law is present or verified.
- Only independently reviewed legal records marked verified are eligible for public legal search.
- Never upload confidential client documents until privacy, access control, encryption, retention and security have been independently assessed.
- Do not treat a search result, similarity score, or historical cross-reference as a legal conclusion.
- Verify the full current text, commencement, amendments, exceptions and transitional/savings provisions against official sources. Consult a qualified advocate for an actual matter.
- No production deployment, live database, Supabase, provider, penetration or legal review is claimed.


## Phase 10 case-law research
The `/case-law` page searches only judgment records independently verified by an administrator. Admin API routes allow manual submissions, pending-review inspection and independent approval. No court website is scraped, no judgment data is preloaded, and no unofficial API is assumed. Use the Supreme Court Reports portal and the e-Committee Judgments and Orders portal to locate original records, then review the source, metadata and full text before submitting. Public search returns source links and a SHA-256 digest of the stored text. The digest checks whether stored text changed; it does not prove authenticity.

Backend endpoints: `GET /api/v1/case-law/search`, `POST /api/v1/case-law/submissions`, `GET /api/v1/case-law/pending`, and `POST /api/v1/case-law/{judgment_id}/review`. Submissions and reviews require an authenticated administrator; a submitter cannot approve their own judgment.

## Phase 11: AI judgment analysis

Phase 11 adds an authenticated, on-demand analysis endpoint for judgments already verified in the case-law collection. Configure `AI_API_KEY`, `AI_BASE_URL` and `AI_MODEL` in the backend environment. The configured provider must expose an OpenAI-compatible `/chat/completions` endpoint. The judgment text stored in the platform is sent to that provider when a signed-in user requests analysis. Review `PHASE_11_STATUS.md` for limitations and verification status. Never submit confidential client documents through this judgment-analysis endpoint.


## Phase 13
See `README_PHASE_13.md` and `PHASE_13_STATUS.md` for multilingual translation setup and limitations.


## Phase 15: Advocate Workspace
See `PHASE_15_STATUS.md` for setup, API endpoints, migration and limitations. The professional workspace requires an administrator-verified advocate profile.


## Phase 16: Payments
See `PHASE_16_STATUS.md`. The `/subscription` page offers fixed-duration prepaid advocate plans. Razorpay credentials must remain in the backend `.env`. Run the latest Alembic migration before using payment endpoints. Test only in Razorpay test mode until webhook, refund, invoice and security workflows are independently validated.

## Phase 17: Platform administration

The restricted administrator dashboard is available at `/admin` after sign-in. Its API is under `/api/v1/admin`. Authorization is checked against the database-backed `user_profiles.account_role` for every endpoint. The first administrator must be provisioned manually by a trusted database operator; there is deliberately no public admin-promotion route. See `PHASE_17_STATUS.md` for endpoint details, setup and limitations.

## Phase 18: Security hardening foundation

See `PHASE_18_STATUS.md`. The API now applies baseline security headers, a configurable request-size check, optional trusted-host validation, request IDs and basic in-memory per-IP rate limiting. Set exact production `CORS_ORIGINS` and `TRUSTED_HOSTS` values. The limiter is not distributed and is not a substitute for a gateway/WAF or Redis-backed rate limiting. Apply request-size limits at the reverse proxy as well.


## Phase 19: Automated QA

See `PHASE_19_STATUS.md` for the added backend regression tests, QA script, validation results and remaining integration-test requirements. Install backend requirements, then run `sh scripts/run_backend_qa.sh` from the project root. Frontend build instructions remain `cd frontend && npm install && npm run build`.

## Phase 20: Deployment foundation

Phase 20 adds Dockerfiles, `docker-compose.yml`, a Caddy reverse proxy, production environment examples, and a deployment runbook at `docs/PHASE_20_DEPLOYMENT.md`. The stack expects managed Supabase services; it does not bundle PostgreSQL. Review the runbook completely before deployment. Do not commit production environment files. The in-memory rate limiter must be replaced or enforced at a shared gateway before scaling beyond a single backend process.


## Phase 21 operations

See `docs/PHASE_21_OPERATIONS.md` for structured logs, `/health`, database `/ready`, protected `/internal/metrics`, alert recommendations and incident response. Configure `MONITORING_METRICS_TOKEN` only in the backend secret environment. Metrics are process-local and require an external collector for production use.

## Phase 22: CI/CD

See `docs/PHASE_22_CICD.md` for GitHub Actions setup, branch protection, manual production deployment, and rollback guidance. Production deployment is deliberately operator-triggered; never commit real secrets.


## Phase 23: Grounded AI legal assistant

The Legal Assistant can call Gemini through the backend using `AI_PROVIDER=gemini`, `AI_API_KEY` and `AI_MODEL`. An OpenAI-compatible provider is also supported with `AI_PROVIDER=openai_compatible`, `AI_BASE_URL` and `AI_MODEL`. The provider key must remain server-side. The model receives only retrieved verified Indian legal excerpts and, if the user selects one, that user's own analyzed document passages. Source IDs are checked against retrieved IDs; if the model fails to cite a valid source, its generated explanation is withheld. See `docs/PHASE_23_AI_INTEGRATION.md` for configuration and limitations.

## Phase 24: Advanced Hybrid Legal Retrieval

Phase 24 improves legal search with BM25-style lexical ranking and Reciprocal Rank Fusion (RRF) over semantic embedding rankings when verified sections have been indexed. The legal assistant now uses the same verified-only hybrid retrieval pipeline and can filter law provisions using the supplied incident date. Search results expose matched terms and score components for inspection.

Embeddings remain in JSONB and are compared in application memory. This is a prototype retrieval implementation, not a pgvector/ANN deployment. Large corpora require a vector index and load/performance evaluation. Search relevance is not a legal conclusion; check official text, commencement, amendments, exceptions and transitional provisions.

## Phase 25: Case Law Intelligence

Phase 25 adds ranked search across verified judgments, court/date filters, generated paragraph segmentation, unverified citation-mention extraction, and text-overlap similar-judgment recommendations. API details and limitations are documented in `docs/PHASE_25_CASE_LAW_INTELLIGENCE.md`. These tools do not establish binding precedent or current validity.


## Phase 26: Precedent and Citation Intelligence

Phase 26 adds a manually curated precedent-treatment register with independent administrator review, citation/title matching against verified local judgments, and a `/precedent-intelligence` research page. Treatment history is evidence-backed and deliberately not represented as a complete citator or definitive current-validity determination. Run Alembic migration `0008_precedent_intelligence` before using the new endpoints. See `docs/PHASE_26_PRECEDENT_INTELLIGENCE.md` and `PHASE_26_STATUS.md`.
