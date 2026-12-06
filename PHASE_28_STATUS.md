# Phase 28 Status

**Status: IMPLEMENTED IN CODE - CI VALIDATION PENDING**

## Implemented

- Added `StorageCleanupTask` model for durable tracking of storage-object cleanup work.
- Added Alembic migration `0009_storage_cleanup_tasks.py`.
- Upload metadata failure now attempts to persist a cleanup task before attempting compensating storage deletion.
- Failed compensating deletion leaves a pending cleanup task when the database is available.
- Document deletion now records `deletion_pending` before deleting the storage object.
- Deletion can be retried when storage deletion succeeds but metadata deletion fails.
- Signed URL creation and document intelligence routes hide documents pending deletion.
- Added an authenticated owner-only endpoint to retry up to 20 pending cleanup tasks.
- Added regression tests for owner scoping of list, signed URL, delete, analyze, analysis read, and Q&A routes.

## Important limitations

- The cleanup retry endpoint is owner-triggered, not a scheduled background worker.
- If the database itself is unavailable during cleanup-task creation, durable cleanup tracking cannot be guaranteed. Operational reconciliation is still required.
- Storage behavior and Supabase bucket policies have not been verified against the live project in this phase.
- The migration has been added to source control but has not been confirmed applied to the deployed database.
- Tests with mocked database behavior do not replace staging integration tests.
- No independent security audit has been performed.

## Validation required

1. Backend compilation and full automated tests pass in GitHub Actions.
2. Frontend type validation and production build pass.
3. Apply migration 0009 to a staging database.
4. Test upload, failed upload compensation, deletion retry, signed URL, and cross-user access with synthetic documents.
5. Confirm private bucket policies and object deletion behavior in Supabase.

Do not upload real legal documents until encryption-key rotation, migration application, private storage policy verification, and staging tests are complete.
