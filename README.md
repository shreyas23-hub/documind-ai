# DocuMind AI

**AI-powered legal information and document intelligence for India**

DocuMind AI is an early-stage platform prototype intended to make Indian legal information easier to explore and legal documents easier to understand. It brings together legal research foundations, document intelligence, grounded AI assistance, and workflows designed for citizens and legal professionals.

> **Project status:** This repository contains an actively developed prototype. Some capabilities are implemented in the codebase but still require configuration, curated legal data, database migrations, integration testing, or independent review. The public website is an early development preview, not proof that every feature described here is operational.

<!--##//- **Live preview:** https://documind-ai-murex.vercel.app/-->
- **Source repository:** https://github.com/shreyas23-hub/documind-ai
- **Hackathon:** Homingo Hackathon Edition 01 | LLM Apps

---

## Table of Contents

- [The Problem](#the-problem)
- [Our Approach](#our-approach)
- [Capabilities and Implementation Status](#capabilities-and-implementation-status)
- [Technology Stack](#technology-stack)
- [Architecture](#architecture)
- [Getting Started](#getting-started)
- [Environment Configuration](#environment-configuration)
- [Legal Data and AI Safeguards](#legal-data-and-ai-safeguards)
- [Security and Privacy](#security-and-privacy)
- [Testing](#testing)
- [Roadmap](#roadmap)
- [Limitations and Disclaimer](#limitations-and-disclaimer)
- [Contributing](#contributing)
- [License](#license)

## The Problem

Legal information can be difficult to access and understand. Statutes, judgments, notices, agreements, and other legal documents often contain dense terminology and lengthy passages. Finding relevant provisions, understanding a document, and identifying reliable sources can take significant time, particularly for people without a legal background.

## Our Approach

DocuMind AI aims to provide a digital workspace where users can:

1. Explore Indian legal information and provisions.
2. Understand uploaded documents through summaries and question answering.
3. Review source passages used to support an answer.
4. Access legal information in supported languages.
5. Use separate workflows intended for citizens and advocates.

The platform is being developed around retrieval-grounded responses. The goal is to retrieve relevant source material first and constrain AI-generated explanations to that material, rather than treating a language model as an independent source of law.

## Capabilities and Implementation Status

The repository has been developed in phases. The table below distinguishes codebase foundations from capabilities that still need operational validation.

| Area | Implementation in the codebase | Qualification |
|---|---|---|
| Legal research | Verified-record filtering, legal provision retrieval, lexical ranking, and hybrid ranking foundations | Coverage and quality depend on a manually curated, current legal corpus. |
| AI legal assistant | Backend integration for Gemini and OpenAI-compatible chat-completions providers, with retrieved-source handling | Requires server-side provider configuration and legal evaluation. A valid source ID does not guarantee every generated statement is correct. |
| Document intelligence | Upload and text-extraction foundations, encrypted extracted text, ownership checks, and document-analysis workflows | Supported formats, storage policies, file limits, and end-to-end behavior must be checked in the target environment. |
| Case-law research | Search over locally stored verified judgments, court/date filters, paragraph extraction, citation-mention extraction, and similar-judgment suggestions | Similarity is not legal authority. Extracted citation mentions are not automatically verified. |
| Precedent intelligence | Manually curated treatment records with administrator review and citation/title lookup against verified local judgments | This is not a complete citator and does not establish the current binding status of a judgment. |
| Advocate workspace | Advocate profile verification and subscription-gated workspace foundations | Requires database setup, administrator verification, and authorization testing. |
| Multilingual assistance | Translation integration configuration and language-selection foundations | Requires valid service credentials, supported-language checks, and quality evaluation. |
| Administration | Restricted administrator APIs and review workflows | The first administrator must be provisioned securely by a trusted database operator. |
| Payments | Razorpay integration foundations | Use test mode only until payment, webhook, refund, invoice, and security flows are independently validated. |
| Deployment and operations | Docker, Docker Compose, Caddy, environment examples, health/readiness endpoints, and operational documentation | These files provide a deployment starting point. They do not prove a production deployment or audit. |

A feature being present in the repository does not mean it is enabled on the live preview or ready for production.

## Technology Stack

### Frontend
- Next.js 15
- React 19
- TypeScript
- Tailwind CSS
- Supabase SSR and JavaScript client libraries
- Lucide icons

### Backend
- Python
- FastAPI
- SQLAlchemy
- Alembic
- Pydantic Settings
- PyJWT
- PyMuPDF
- python-docx
- Cryptography

### Data and integrations
- PostgreSQL
- Supabase Authentication and Storage
- Gemini API or an OpenAI-compatible AI provider (optional, backend-configured)
- Optional embedding provider for semantic retrieval
- Optional BHASHINI translation service
- Razorpay payment integration foundations

## Architecture

```text
                 ┌──────────────────────────┐
                 │       Web Browser        │
                 └────────────┬─────────────┘
                              │
                              ▼
                 ┌──────────────────────────┐
                 │  Next.js / React Client  │
                 │  Authentication & UI     │
                 └────────────┬─────────────┘
                              │ HTTPS API
                              ▼
                 ┌──────────────────────────┐
                 │     FastAPI Backend      │
                 │ Auth • Research • Docs   │
                 │ AI orchestration         │
                 └──────┬─────────┬─────────┘
                        │         │
              ┌─────────▼───┐ ┌───▼────────────────┐
              │ PostgreSQL  │ │ External Providers │
              │ Legal data  │ │ AI / Translation   │
              │ User data   │ │ Payment (optional) │
              └─────────────┘ └────────────────────┘
                        │
              ┌─────────▼─────────┐
              │ Supabase Storage  │
              │ Private documents│
              └───────────────────┘
```

This diagram shows the intended service relationships. Actual availability depends on environment configuration, database migrations, provider credentials, and deployment setup.

## Getting Started

### Prerequisites

- Git
- Node.js 20 or newer
- Python 3.10 or newer
- PostgreSQL
- A Supabase project for authentication and private document storage
- Optional AI-provider credentials for AI-generated responses

### 1. Clone the repository

```bash
git clone https://github.com/shreyas23-hub/documind-ai.git
cd documind-ai
```

### 2. Set up the backend

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment.

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

**Linux / macOS / Termux**
```bash
source .venv/bin/activate
```

Install dependencies and create your local environment file:

```bash
pip install -r requirements.txt
cp .env.example .env
```

On Windows, use `Copy-Item .env.example .env` instead of `cp`.

Edit `backend/.env` with your local database and Supabase configuration. Do not commit this file.

Apply database migrations:

```bash
alembic upgrade head
```

Start the API:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`. If enabled by the application, interactive API documentation is available at `http://localhost:8000/docs`.

### 3. Set up the frontend

Open a second terminal from the repository root:

```bash
cd frontend
npm install
cp .env.example .env.local
```

On Windows PowerShell, use `Copy-Item .env.example .env.local`.

Set the public Supabase URL, the Supabase publishable/anonymous browser key, and the backend API base URL in `frontend/.env.local`.

Start the development server:

```bash
npm run dev
```

Open `http://localhost:3000`.

### 4. Build the frontend for production

```bash
cd frontend
npm run build
npm start
```

## Environment Configuration

Use `backend/.env.example` and `frontend/.env.example` as the configuration references.

Typical backend settings include:

- `DATABASE_URL`
- `SUPABASE_URL`
- `SUPABASE_JWKS_URL`
- `SUPABASE_JWT_ISSUER`
- `SUPABASE_ANON_KEY`
- `DOCUMENT_BUCKET`
- `DOCUMENT_TEXT_ENCRYPTION_KEY`
- `AI_PROVIDER`
- `AI_API_KEY`
- `AI_MODEL`
- Optional `AI_BASE_URL`
- Optional translation and payment provider settings

Typical frontend settings include:

- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`
- `NEXT_PUBLIC_API_BASE_URL`

**Never put private API keys, database passwords, encryption keys, payment secrets, or service-role keys in frontend variables or source code.** Variables prefixed with `NEXT_PUBLIC_` are exposed to the browser.

Generate a new document-encryption key for each environment using the command documented in `backend/.env.example`. Keep the key stable and back it up securely. Losing it may make previously encrypted extracted text unreadable. If a key has been exposed, rotate it using a planned data re-encryption procedure.

## Legal Data and AI Safeguards

DocuMind AI is designed around the following safeguards:

- Public legal research should use only records independently reviewed and marked verified.
- User-uploaded documents are user-provided material, not authoritative statements of law.
- Retrieved source identifiers are checked against the retrieved set before model-generated citations are accepted.
- If the system cannot establish an acceptable source basis, it should avoid presenting an unsupported AI explanation.
- Similarity scores, citation matches, and precedent-treatment entries must not be treated as definitive legal conclusions.
- Legal material must be checked for jurisdiction, commencement, amendments, exceptions, transitional provisions, and current validity.
- AI-generated content must be checked against the original source.

The database is not automatically populated with a complete, authoritative Indian legal corpus. Legal records require careful sourcing, curation, and review.

## Security and Privacy

Legal documents may contain sensitive personal and case-related information. Before using real documents:

1. Confirm that document storage is private and storage policies enforce per-user access.
2. Verify authentication and authorization on the backend, not only in the frontend.
3. Review encryption, key management, backups, retention, and deletion procedures.
4. Review the privacy and data-handling terms of every external AI or translation provider before sending document content.
5. Test access isolation between users, advocates, and administrators.
6. Use synthetic or public sample documents for demonstrations and development.
7. Never commit `.env` files, credentials, database dumps, private documents, or encryption keys.

The repository includes security foundations, but these do not replace an independent security assessment or penetration test.

## Testing

Run backend tests from the `backend` directory:

```bash
pytest -q
python -m compileall -q app tests
```

A repository-level QA script is also provided:

```bash
sh scripts/run_backend_qa.sh
```

Build the frontend:

```bash
cd frontend
npm install
npm run build
```

Tests that mock external services do not prove that live Supabase, AI-provider, translation, or payment integrations are configured correctly. Run integration and end-to-end tests in a safe staging environment before relying on those services.

For further technical details, review the phase documentation in the repository, including:

- `PHASE_25_STATUS.md`
- `PHASE_26_STATUS.md`
- `docs/PHASE_20_DEPLOYMENT.md`
- `docs/PHASE_21_OPERATIONS.md`
- `docs/PHASE_22_CICD.md`
- `docs/PHASE_23_AI_INTEGRATION.md`
- `docs/PHASE_25_CASE_LAW_INTELLIGENCE.md`
- `docs/PHASE_26_PRECEDENT_INTELLIGENCE.md`

## Roadmap

Development priorities include:

- Completing and validating the end-to-end citizen document workflow.
- Improving legal-source coverage, provenance, and update processes.
- Evaluating grounded answers against reviewed legal questions and source passages.
- Completing privacy, authorization, retention, and document-deletion reviews.
- Validating multilingual assistance for supported Indian languages.
- Testing advocate workflows and payment flows in a controlled environment.
- Conducting independent legal, privacy, and security reviews before any production launch.

## Limitations and Disclaimer

DocuMind AI is an early-stage prototype, not a production-certified legal service.

- Legal corpus completeness, freshness, and accuracy are not guaranteed.
- Case-law and precedent features are limited to records curated in the platform.
- The precedent register is not a complete citator.
- AI output may be incomplete or incorrect, even when source references are included.
- Provider availability, model names, pricing, quotas, and data-handling terms may change.
- Deployment files and health endpoints do not establish production readiness.
- No claim is made of legal certification, guaranteed outcomes, production-scale performance, or independent security approval.

DocuMind AI is intended to support access to general legal information and document understanding. It does **not** provide professional legal advice, create an advocate-client relationship, or replace consultation with a qualified legal professional. Users should verify legal information against authoritative, current sources and consult a qualified advocate before taking action in a legal matter.

## Contributing

Contributions, issue reports, and suggestions are welcome.

1. Fork the repository.
2. Create a focused feature branch.
3. Make changes with appropriate tests and documentation.
4. Do not include real personal data, confidential legal documents, or secrets in commits.
5. Open a pull request describing the change and its validation.

For security-sensitive issues, do not publish exploit details or private data in a public issue. Contact the maintainers through a private channel.

## License

No license has been specified in this README. Unless and until a license file is added, all rights remain with the respective copyright holder and reuse should not be assumed.
