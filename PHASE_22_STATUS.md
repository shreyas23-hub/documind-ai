# Phase 22 status: CI/CD and automated deployment foundation

## Added

- `.github/workflows/ci.yml`: backend tests/compilation, frontend build, and Docker image build jobs.
- `scripts/deploy_production.sh`: operator-triggered deployment script with environment checks, image build, Alembic migration, and Compose restart.
- `docs/PHASE_22_CICD.md`: GitHub setup, branch protection, secrets, deployment, rollback, and release checklist.

## Safety decisions

- No automatic production deployment on push.
- No credentials or environment secrets included.
- TypeScript validation is temporarily non-blocking and must be made blocking after frontend cleanup.
- Database migration rollback is not automated; blindly downgrading can cause data loss.

## Validation

The archive was checked for ZIP integrity. Workflow YAML and shell syntax are checked during packaging where tools are available. GitHub Actions itself, remote Docker builds, staging, and production deployment have not been executed from this environment.
