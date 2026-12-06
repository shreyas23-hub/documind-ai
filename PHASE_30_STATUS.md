# Phase 30: Storage Cleanup Security and Migration Validation

## Scope

Phase 30 strengthens the authenticated retry path for durable Supabase Storage cleanup tasks and defines the validation required before production use.

## Implemented in this phase

- Added an explicit storage-key namespace guard.
- Cleanup retry requests now refuse to operate on an object whose key does not begin with the authenticated user's UUID namespace.
- Mismatched tasks are marked failed with the non-sensitive error code `storage_key_owner_mismatch`.
- Added automated tests for owner namespace matching, foreign-key rejection without a storage delete, and successful cleanup of an owner-scoped key.

## Validation status

The code changes are committed to the default branch. GitHub Actions must pass before these changes are considered verified.

The following are not yet confirmed:

- Applying Alembic migration `0009_storage_cleanup_tasks` to the target database.
- Confirming the database's current Alembic revision.
- Live Supabase private-bucket upload, signed URL, delete, and retry behavior.
- Failure-injection testing against a staging Supabase project.
- End-to-end testing with synthetic PDFs and DOCX files.

## Staging migration procedure

Do not run migrations against production until a database backup and a reviewed migration plan exist.

1. Confirm the staging `DATABASE_URL` points to the intended staging database.
2. From the backend directory, inspect the current revision:

   ```bash
   alembic current
   ```

3. Review pending SQL without applying it:

   ```bash
   alembic upgrade head --sql
   ```

4. After confirming a recent staging backup and the expected target database, apply:

   ```bash
   alembic upgrade head
   ```

5. Confirm the result:

   ```bash
   alembic current
   ```

Expected head revision: `0009_storage_cleanup_tasks`.

## Security constraints

- Use synthetic documents for staging tests.
- Never place service-role credentials or encryption keys in frontend variables, source control, issue comments, or chat.
- The previously exposed document encryption key must be rotated before processing real legal documents. Plan re-encryption or controlled migration of existing ciphertext before discarding the old key.
- The cleanup endpoint remains authenticated and only processes tasks belonging to the current owner.
- A passing CI workflow does not prove live database or object-storage behavior.

## Exit criteria

Phase 30 can be considered validated only after backend tests and frontend checks pass, the migration is applied and verified in staging, and storage failure/retry scenarios pass against a non-production Supabase project.
