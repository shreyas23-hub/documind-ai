# Phase 15: Advocate Workspace

## Implemented
- Advocate-only API guarded by both `account_role=advocate` and `advocate_verification=verified`.
- Advocate-owned client records, matters, hearings and tasks.
- Ownership checks before associating a client or matter with a record.
- API list/create operations for clients, matters, hearings and tasks; task completion.
- Advocate workspace page with matter/task creation and task completion.
- Migration `0006_advocate_workspace.py`.

## API
- `GET /api/v1/advocate-workspace/overview`
- `GET|POST /api/v1/advocate-workspace/clients`
- `GET|POST /api/v1/advocate-workspace/matters`
- `GET|POST /api/v1/advocate-workspace/hearings`
- `GET|POST /api/v1/advocate-workspace/tasks`
- `PATCH /api/v1/advocate-workspace/tasks/{task_id}/complete`

Every endpoint requires a valid Supabase bearer token and a verified advocate profile. The API scopes queries by the authenticated user's ID. Client and matter IDs belonging to another advocate are rejected as not found.

## Migration and startup
From `backend/`:
```bash
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Security and scope limits
- Do not change a user's role or advocate verification from a client-controlled request. Verification must be performed by an authorized administrator through a separately controlled process.
- Client contact details and notes are sensitive. Collect only what is necessary and use synthetic data during development.
- This phase does not include encryption-at-rest beyond the database/provider's configured encryption, a client portal, calendar sync/notifications, billing, file-to-matter linking, document-level ACLs, audit export or multi-user law-firm teams.
- No claim of compliance, production readiness or security audit is made.
- Hearing dates are user-entered and must be confirmed against official court records.

## Verification status
The archive was integrity checked and Python source files were syntax-compiled. Database migration, live Supabase authentication, authorization against a real database, frontend production build and Android browser testing require a configured environment and were not run in this build.
