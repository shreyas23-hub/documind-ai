# DocuMind AI Phase 18: Security Hardening Foundation

## Included
- ASGI security middleware adds `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `Cache-Control: no-store`, and a request ID.
- HSTS is added only when the request is served over HTTPS (or a trusted proxy supplies `X-Forwarded-Proto: https`). Configure the reverse proxy to overwrite, not pass through, forwarded headers.
- Request body `Content-Length` cap, with configurable maximum.
- Basic per-IP/per-route in-memory rate limiting with separate tighter thresholds for selected authentication/payment routes.
- Optional TrustedHostMiddleware allowlist.
- Matching baseline browser security headers in Next.js.
- Security middleware tests.

## Configuration
Set `TRUSTED_HOSTS` to comma-separated API hostnames in deployment. Set `CORS_ORIGINS` to exact frontend origins. Tune `REQUEST_BODY_LIMIT_BYTES`, `RATE_LIMIT_PER_MINUTE`, and `AUTH_RATE_LIMIT_PER_MINUTE` for the expected deployment.

## Important limitations
- Rate limiting is in-memory and per process. It is not distributed, does not survive restarts, and can be bypassed by rotating IPs. Use a gateway/WAF or Redis-backed limiter for multi-worker/public deployment.
- The request body cap checks `Content-Length`; chunked requests without that header need an upstream proxy limit. Configure the reverse proxy too.
- HSTS and forwarded-proto handling require a correctly configured trusted reverse proxy. Do not trust arbitrary client-supplied forwarded headers.
- This phase does not implement a full CSP because the current frontend's third-party auth/payment scripts need a reviewed allowlist first.
- No independent penetration test, dependency audit, live Supabase/DB test, TLS deployment test, or frontend production build is claimed.
- Do not upload real confidential legal documents until storage policies, encryption/key rotation, access logs, backups, retention, incident response and independent security review are validated.
