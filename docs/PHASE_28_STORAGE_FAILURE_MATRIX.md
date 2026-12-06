# Phase 28 Storage Failure Matrix

| Operation | Failure point | Risk in current flow | Required behavior |
|---|---|---|---|
| Upload | Storage upload fails | No database row should be created | Return an error; do not create metadata |
| Upload | Storage succeeds, metadata commit fails | Object may remain orphaned if compensating delete fails | Persist a cleanup task or expose a recoverable orphan record |
| Delete | Storage delete fails | Metadata remains and object remains | Return an error; retain metadata |
| Delete | Storage delete succeeds, metadata commit fails | Metadata points to a missing object | Record a recoverable deletion state; do not claim completion |
| Signed URL | Storage signing fails | User may see a generic failure | Return a safe error without leaking provider response |
| Processing | Worker/process terminates | Record may remain in processing | Use a bounded stale-state recovery policy |
| Cross-user request | User supplies another owner's document ID | Unauthorized metadata or object disclosure | Return the same not-found response and perform no storage call |

## Invariants

1. A document row is always scoped by authenticated owner.
2. Storage keys are opaque and derived from the authenticated owner and document ID.
3. Storage operations use the authenticated user's token, not a browser-supplied storage key.
4. Partial failures are durable and observable.
5. Cleanup retries are idempotent and bounded.
6. No operation logs sensitive document contents or credentials.

## Test matrix

- Owner A uploads and lists a synthetic document.
- Owner B cannot list Owner A's document.
- Owner B cannot analyze, ask questions about, sign a URL for, or delete Owner A's document.
- Storage upload failure creates no metadata.
- Metadata commit failure triggers cleanup; cleanup failure is recorded.
- Storage delete failure leaves metadata intact.
- Metadata delete failure after object deletion is recorded for reconciliation.
- Repeated cleanup attempts do not create duplicate tasks or corrupt metadata.
