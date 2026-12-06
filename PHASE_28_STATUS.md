# Phase 28 Status

**Status: IN PROGRESS - DESIGN AND CODE REVIEW**

Phase 28 addresses storage and database consistency, ownership isolation, and recoverable cleanup.

## Findings from review of the current document routes

1. Upload writes the object to Supabase Storage before committing metadata. If the metadata commit fails and the compensating storage delete also fails, the object is orphaned. The current code ignores that cleanup failure.
2. Delete removes the storage object before deleting the database row. If the database commit then fails, metadata remains but the object is gone.
3. The current document routes do filter records by authenticated owner. Endpoint-level tests with two different users are still needed to prove that behavior across every document operation.
4. There is no persistent cleanup queue or reconciliation record for partial storage failures.
5. The current `processing` state has no automatic stale-job recovery.

## Phase 28 implementation sequence

- 28.1 Add a persistent storage-operation/cleanup record and migration.
- 28.2 Make upload compensation failures observable and retryable.
- 28.3 Make deletion a recoverable state transition rather than an unsafe two-system transaction.
- 28.4 Add endpoint tests proving cross-user isolation for list, analyze, Q&A, signed URL, and delete.
- 28.5 Add bounded cleanup retry and operator-visible failure state.
- 28.6 Verify private bucket behavior in staging using synthetic documents only.

## Safety constraints

- Never use real citizen legal documents in tests.
- Never log document contents, access tokens, signed URLs, or encryption keys.
- Never report a successful deletion while either storage object or metadata remains.
- Do not claim the Supabase bucket is private based only on application code.
- Do not mark the phase complete until automated tests and staging integration checks pass.

## Current limitations

No cleanup queue or migration has been deployed yet. This file records the review findings and planned implementation; it is not evidence that the fixes are complete.
