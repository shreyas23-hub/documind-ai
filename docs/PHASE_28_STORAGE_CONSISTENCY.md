# Phase 28: Storage Consistency and Ownership Verification

## Objective

Close the remaining high-risk gaps in the document lifecycle before adding more AI features.

## Work packages

1. Add endpoint-level tests using two distinct authenticated users and prove that the second user cannot list, analyze, ask questions about, sign a URL for, or delete the first user's document.
2. Add upload compensation tests for database commit failure after successful object storage upload.
3. Make cleanup failures observable and recoverable. Do not silently claim that a file was deleted when the storage object or metadata remains.
4. Add a reconciliation strategy for orphaned storage objects and orphaned metadata.
5. Add stale-processing recovery with a bounded retry policy and safe concurrency behavior.
6. Verify private bucket policies and signed URL expiry in a staging Supabase project using synthetic documents.
7. Confirm database migrations are applied before considering deployment validation complete.

## Acceptance criteria

- Cross-user access is consistently denied without disclosing whether another user's document exists.
- Failed upload cleanup is recorded for retry or operator review.
- Delete behavior has a documented consistency model and never silently reports full success after a partial failure.
- Stale processing can be safely retried without duplicate extraction or lost data.
- Tests cover both success and failure paths.
- Staging verification uses synthetic documents only.

## Explicit exclusions

- OCR.
- External AI-provider transmission of private document text.
- Claims of production readiness or legal advice.
