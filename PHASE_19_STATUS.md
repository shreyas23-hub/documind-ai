# DocuMind AI Phase 19: Automated Testing and Quality Assurance

## Scope delivered
- Expanded backend automated coverage for document intelligence analysis, keyword evidence retrieval, encrypted extraction round-trips, invalid encryption keys, request IDs, HTTPS-only HSTS behavior, and rate-limit client isolation.
- Updated advocate workspace tests to match the actual subscription-gated authorization function. The tests cover citizen denial, unverified advocate denial, verified advocate without an active subscription, and verified advocate with a subscription.
- Added a QA check that the database engine is created lazily rather than during module import. API imports and unit tests can run without an installed PostgreSQL driver; real database operations still require the configured PostgreSQL driver and service.
- Updated the API root metadata to report Phase 19.
- Added `scripts/run_backend_qa.sh` to compile backend source/tests and run pytest.

## Run locally

Backend (Python 3.10+ recommended):

```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m compileall -q app tests
python -m pytest -q
```

Or from the repository root, run `sh scripts/run_backend_qa.sh` after installing backend requirements.

Frontend:

```bash
cd frontend
npm install
npm run build
```

## Validation performed for this archive
- Backend Python compilation: passed.
- Backend pytest suite: **56 passed** in the build environment.
- ZIP integrity: passed after packaging.
- Frontend production build: not run; frontend dependencies were not installed and network package installation was unavailable in the build environment.
- PostgreSQL integration, Supabase live authentication, Razorpay live/test transaction flow, browser end-to-end tests, and deployment tests: not run.

## Known gaps
- Tests use isolated/unit-level checks and do not replace integration tests against a disposable PostgreSQL database.
- No Playwright/Cypress browser suite is included.
- No live Supabase, Razorpay, OCR, BHASHINI or external AI-provider calls were made.
- No legal correctness certification, privacy audit, penetration test, or independent security review is implied.
- Do not use real confidential legal documents or accept live payments until environment-specific integration, security, backup, retention and incident-response checks are completed.
