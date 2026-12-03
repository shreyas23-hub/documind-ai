# Phase 21: Monitoring, logging and incident management

## Delivered in this phase

- Structured JSON request logs to stdout, suitable for Docker log collection.
- Request method, normalized route, response status and elapsed milliseconds are recorded.
- Query strings, request/response bodies, authorization headers, cookies, client IPs and document contents are intentionally not logged.
- Process-local low-cardinality request counters and duration totals in Prometheus text format.
- Token-protected `/internal/metrics` endpoint. It returns 404 when the token is unset or invalid.
- `/health` liveness endpoint and `/ready` database readiness endpoint. Readiness returns a generic 503 and does not expose connection details.
- Incident response checklist and operational alert recommendations.

## Configuration

Set `MONITORING_METRICS_TOKEN` in `backend/.env.production` to a long random secret. Generate one with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Keep the token server-side. Do not expose it through a `NEXT_PUBLIC_` variable, frontend code, screenshots or support tickets. Restart the backend after changing it.

## Endpoints

- `GET /health`: process liveness only. It does not prove the database or third-party services work.
- `GET /ready`: runs `SELECT 1` against PostgreSQL. A 503 means the API cannot currently confirm database readiness.
- `GET /internal/metrics`: requires `Authorization: Bearer <MONITORING_METRICS_TOKEN>`; intended for a private monitoring collector.

Example:

```bash
curl -fsS https://YOUR_DOMAIN/health
curl -fsS https://YOUR_DOMAIN/ready
curl -fsS -H "Authorization: Bearer $MONITORING_METRICS_TOKEN" https://YOUR_DOMAIN/internal/metrics
```

Do not put the token directly in shell history. Prefer a protected environment variable or secret manager.

## Suggested alert conditions

Configure these in an external monitoring service. This repository does not run an alert manager or send notifications itself.

- Public `/health` fails for 2-3 consecutive checks: page the operator.
- `/ready` returns non-200 for 2-3 consecutive checks: investigate database connectivity and connection-pool health.
- HTTP 5xx ratio rises above your baseline for 5 minutes: investigate application errors and dependencies.
- Sustained 429 responses: review abuse patterns and rate-limit capacity; do not automatically block legitimate users without review.
- Disk usage above 80%, memory pressure, container restarts or certificate renewal failures: notify the operator.
- Failed backup or restore drill: treat as a high-priority operational incident.

Set thresholds based on measured traffic and service objectives. The in-process metrics are not durable and reset on process restart. They are not aggregated across replicas. Use a managed Prometheus/OpenTelemetry collector and shared metrics backend for multi-instance production.

## Incident response checklist

1. Record detection time, affected service, symptoms and an incident owner.
2. Preserve relevant infrastructure logs and monitoring snapshots. Restrict access because metadata may be personal.
3. Determine scope using minimum necessary metadata. Do not copy legal document contents into tickets or chat channels.
4. Contain the issue: disable affected functionality, revoke compromised credentials, or isolate a service where justified.
5. Preserve evidence and avoid destructive cleanup before the investigation owner approves it.
6. Restore from a known-good release or tested backup when required. Verify database and private-file consistency.
7. Assess whether personal data or confidential legal documents may have been exposed. Escalate to the organization's privacy/legal lead and follow applicable notification obligations after qualified review.
8. Communicate verified facts only. Do not speculate about the cause or impact.
9. Document root cause, timeline, remediation, and preventive actions.
10. Run a post-incident review and track corrective actions to closure.

## Log retention and privacy

The application writes logs to stdout; retention, access control, encryption, deletion and alert routing must be configured at the host or logging-provider layer. Do not enable request-body logging. Restrict log access and retention to what is operationally necessary. Review all future log fields for personal information before adding them.

## Known limitations and not tested

- Counters are in-memory and per process, not durable, not aggregated and not a substitute for a production telemetry stack.
- No external error tracker, distributed tracing, alert delivery, on-call schedule or incident ticket integration is configured.
- `/ready` tests only a basic database query. It does not test Supabase Auth, object storage, AI providers, BHASHINI or Razorpay.
- No live database outage, collector scrape, alert delivery, load test or incident drill was performed as part of this source package.
- The metrics token protects the endpoint at the application layer. Restrict network access to the collector at the reverse proxy/firewall as an additional control.
