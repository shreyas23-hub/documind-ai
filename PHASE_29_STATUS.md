# Phase 29: Operational Baseline and Release Consistency

## Implemented in this phase

- Align the FastAPI application version, root response, liveness response, and readiness response to Phase 29.
- Keep `/health` as a dependency-independent liveness probe.
- Keep `/ready` as a database connectivity probe using `SELECT 1`.
- Keep process metrics at `/internal/metrics`, hidden from the public OpenAPI schema and protected by a bearer token configured through `MONITORING_METRICS_TOKEN`.
- Make TypeScript validation a required CI step rather than allowing it to fail without failing the workflow.

## Operational limitations

- The request metrics are in-memory and process-local. They reset on restart and are not aggregated across multiple workers or replicas.
- The current rate limiter is also in-memory and process-local. It is not a distributed rate limiter and should not be treated as sufficient protection for a horizontally scaled deployment.
- The readiness endpoint verifies database connectivity only. It does not prove that migrations are current, Supabase Storage is reachable, AI providers are configured, or document processing is healthy.
- The current observability middleware records method, route template, status group, and duration. It intentionally does not log request bodies, document contents, query strings, or authorization headers.
- Request body size enforcement currently depends on a valid Content-Length header. Reverse proxy and ASGI-level limits must also be configured to protect chunked or streamed requests.
- Rate limiting currently uses the immediate ASGI client address. Production proxy deployments must configure trusted proxy handling carefully before relying on client-IP limits.
- No production migration, external provider integration, multi-replica load test, or real legal-document workflow is certified by this phase.

## Validation

The Phase 28 GitHub Actions run passed frontend production build, backend compilation and tests, and both Docker image builds. Phase 29 changes trigger a new CI run. Do not treat Phase 29 as validated until that run completes successfully.

## Required production follow-up

1. Run Alembic migrations against a staging database and verify the resulting schema before production.
2. Rotate any encryption key that has been exposed outside the deployment secret store. Preserve the ability to decrypt existing ciphertext before changing keys.
3. Move rate limiting and metrics aggregation to shared infrastructure for multi-worker or multi-replica deployment.
4. Configure request-size limits at the ingress/reverse proxy and test streamed uploads.
5. Add integration tests for database migrations, private object storage access, document upload, deletion cleanup, and provider failure paths.
6. Perform an end-to-end test using synthetic documents only.
7. Verify Vercel and backend deployment health independently from GitHub CI.

## Release status

Phase 29 implementation is committed. CI verification is pending. This phase does not declare the application production-ready.
