# Phase 22: CI/CD and release management

## Included

- GitHub Actions CI for backend compilation and pytest, frontend dependency installation and Next.js build, and Docker image builds.
- A server-side deployment script that checks required environment files, validates the production environment, builds images, applies Alembic migrations, and updates Compose services.
- Release, rollback, secret-handling, and branch-protection guidance.

## GitHub setup

1. Create a private GitHub repository and push this project to the `main` branch.
2. Commit the `.github/workflows/ci.yml` workflow.
3. Open a pull request. CI runs automatically for pull requests and pushes to `main`.
4. In repository Settings, enable branch protection for `main`: require pull requests, require the CI checks, block force pushes, and restrict deletion.
5. Review dependency updates and security alerts before merging. Do not store `.env` files, API keys, Supabase service-role keys, Razorpay secrets, SSH private keys, or database passwords in Git.

## CI notes

- The workflow uses example Supabase public values only to allow a build. They are not real credentials.
- TypeScript validation is currently non-blocking (`continue-on-error`) because the existing frontend has not yet been fully type-checked. Make it blocking after resolving all reported issues.
- The workflow uses `npm install` because the supplied frontend project does not include a committed package-lock file. For reproducible CI, generate and commit `frontend/package-lock.json`, then change the workflow to `npm ci`.
- Docker builds validate image construction only. They do not prove that the application can connect to production Supabase, Razorpay, AI services, or a live database.

## Manual production deployment

Deployment is intentionally not triggered automatically by a Git push. This avoids deploying unreviewed changes or running migrations against production without an operator decision.

On the production server:

```sh
git pull --ff-only origin main
cp .env.production.example .env.production
# Configure real values in .env.production and backend/.env.production.
sh scripts/deploy_production.sh
```

Do not overwrite existing production environment files when updating. Back up the database and verify the target release before migrations. Use a staging environment first.

## Rollback

1. Stop and identify the failed release. Preserve logs for investigation.
2. Check whether the database migration is backward-compatible. Do not blindly downgrade migrations or restore an old application against a changed schema.
3. If the schema is compatible, check out the last known-good commit and rebuild/restart the Compose services.
4. If data/schema changes are involved, restore from a tested database backup using the documented recovery procedure. Confirm backup integrity and recovery point before proceeding.
5. Verify `/health`, `/ready`, authentication, document ownership, admin authorization, and payment test-mode flows.

## Required release checklist

- CI checks pass and code review is complete.
- Staging deployment and smoke tests pass.
- Database backup and restore procedure have been tested.
- Secrets are supplied through protected server environment files or a secret manager.
- Migration impact and rollback strategy are reviewed.
- HTTPS, DNS, monitoring, rate limiting, and alert routing are configured.
- Payment provider remains in test mode until a separate live-payment approval.
- Legal corpus provenance and legal-content review remain separate release requirements.

## Limitations

This phase does not create a GitHub repository, configure branch protection, provision cloud infrastructure, store GitHub secrets, or perform a live deployment. CI cannot establish legal accuracy, security compliance, or production readiness. The deploy script assumes Docker Compose and the existing Phase 20 deployment layout are installed on the server.
