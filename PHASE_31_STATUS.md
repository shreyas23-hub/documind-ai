# Phase 31: Live Deployment Verification

**Status: IN PROGRESS — live verification not yet completed.**

## Objective

Verify the deployed DocuMind AI frontend, backend, Supabase configuration, and core document workflow without claiming production readiness from CI results alone.

## Known deployment targets

- Frontend: https://documind-ai-murex.vercel.app/
- Backend: Render service configured previously. Its exact public URL must be confirmed from the Render dashboard or deployment environment before probing it.
- Repository: https://github.com/shreyas23-hub/documind-ai

## Evidence available at phase start

- Latest known GitHub Actions run: 47651216966.
- Frontend dependency installation, TypeScript validation, and Next.js production build passed.
- Backend dependency installation, compilation, and automated tests passed.
- Backend and frontend Docker image builds passed.
- These checks do not establish that the deployed services are reachable or correctly configured.
- Automated access to the frontend URL was not available during initial verification. Live frontend status is therefore unverified.
- The Render backend URL and live health response have not yet been confirmed.
- Staging database migration 0009 and live Supabase Storage behavior remain unverified.

## Verification checklist

- [ ] Confirm latest Vercel deployment is Ready and tied to the intended commit.
- [ ] Load the public frontend and inspect browser/runtime errors.
- [ ] Confirm the configured backend base URL is correct and reachable.
- [ ] Check backend root, liveness, and readiness endpoints.
- [ ] Verify CORS allows only the intended frontend origin(s).
- [ ] Verify Supabase authentication sign-in and sign-out.
- [ ] Confirm staging database backup and current Alembic revision.
- [ ] Review and apply pending migrations to staging only.
- [ ] Verify private storage bucket policies.
- [ ] Upload synthetic PDF and DOCX files.
- [ ] Verify extraction, summary, grounded Q&A, and page evidence.
- [ ] Verify cross-user access is denied.
- [ ] Verify deletion and cleanup retry behavior.
- [ ] Verify multilingual and voice integrations where credentials are configured.
- [ ] Record results, logs, and remaining defects.

## Safety gates

- Do not run migrations against production during initial verification.
- Do not use real legal documents or personal data during testing.
- Do not paste API keys, database URLs, JWTs, or encryption keys into chat or source control.
- The document encryption key previously exposed outside the deployment secret store must be rotated using a controlled plan that preserves access to existing ciphertext.
- A successful CI run or health endpoint alone is not production certification.

## Exit criteria

Phase 31 is complete only when the deployed frontend and backend are reachable, authentication and staging database/storage integration are verified, and the core document workflow passes end-to-end tests using synthetic documents. Any untested integration must remain explicitly marked unverified.
