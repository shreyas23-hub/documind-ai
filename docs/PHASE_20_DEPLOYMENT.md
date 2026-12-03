# Phase 20: Production deployment runbook

This deployment package is a Docker-based starting point for a single Linux VPS. Caddy terminates HTTPS and routes requests to the Next.js frontend and FastAPI backend. PostgreSQL, authentication and private object storage are expected to be provided by a managed Supabase project. No database is bundled in this Compose stack.

## 1. Prerequisites

- A Linux VPS with Docker Engine and the Docker Compose plugin.
- A domain name whose A/AAAA records point to the VPS.
- Ports 80 and 443 reachable from the internet; SSH restricted to trusted administrators.
- A Supabase project with the required database schema and private Storage bucket.
- Razorpay test credentials only until payment flows have been validated.

Do not deploy real client documents or accept live payments as part of this initial rollout.

## 2. Configure DNS and environment

1. Point `app.example.com` (or your chosen hostname) to the server.
2. Copy `.env.production.example` to `.env.production` and set the actual domain and public Supabase browser values.
3. Copy `backend/.env.production.example` to `backend/.env.production`.
4. Set the managed PostgreSQL connection string, Supabase URL/JWKS/issuer, and the matching public project key.
5. Generate a Fernet key with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. Store it in a secrets manager or protected server environment. Back it up securely. Losing it can make previously encrypted extracted text unreadable.
6. Set `CORS_ORIGINS` to the exact HTTPS origin and `TRUSTED_HOSTS` to the hostname, without scheme or path.
7. Keep AI, BHASHINI and Razorpay secrets in `backend/.env.production` only. Do not prefix secrets with `NEXT_PUBLIC_`.
8. Set Supabase Auth Site URL and redirect allowlist to the production origin and the exact callback paths used by the app.

Protect both environment files (`chmod 600`). Never commit them.

## 3. Validate and deploy

From the repository root:

```bash
python scripts/check_production_env.py
docker compose --env-file .env.production config
docker compose --env-file .env.production build
docker compose --env-file .env.production run --rm backend alembic upgrade head
docker compose --env-file .env.production up -d
```

The migration command is a one-off operation. Run it once per release after reviewing the migration and taking a database backup. Do not automatically run migrations concurrently from every application replica.

Check status and logs:

```bash
docker compose --env-file .env.production ps
docker compose --env-file .env.production logs --tail=200 backend frontend caddy
curl -fsS https://YOUR_DOMAIN/health
```

Caddy obtains and renews TLS certificates automatically when DNS and public ports are correct. The backend is not published directly to the host; public traffic should enter through Caddy.

## 4. Database, storage and backups

- Configure automated managed-Postgres backups and point-in-time recovery in Supabase according to the selected plan. This repository does not create or verify backups.
- Define and test a restore procedure in a separate staging project before production data is accepted.
- Confirm the document bucket is private and storage policies prevent cross-user access.
- Confirm database backups, uploaded files and the Fernet encryption key have compatible retention and recovery procedures.
- Never put database dumps, `.env.production`, uploaded legal documents or encryption keys in the application image or Git repository.

## 5. Operational controls

- Monitor Caddy, frontend and backend logs; configure external log retention and alerting. Logs may contain personal metadata, so apply access and retention controls.
- Keep Docker images and dependencies patched. Rebuild and redeploy on security updates.
- Restrict SSH, enable host firewall rules, use non-root host administration, and monitor disk capacity.
- Set resource limits and a tested restart/rollback process at the hosting layer.
- Configure an incident response contact and process for suspected data exposure.
- The current API rate limiter is in-memory and is not shared between workers or replicas. Keep a single backend process for this prototype or replace it with a shared Redis/gateway limiter before horizontal scaling.
- `--forwarded-allow-ips *` is used inside the backend container because the Compose network does not publish the backend port. Do not publish port 8000 directly or attach untrusted containers to this network.

## 6. Release verification checklist

- [ ] Environment checker passes and no placeholders remain.
- [ ] DNS resolves to the deployment server and HTTPS certificate is valid.
- [ ] `/health` returns HTTP 200 through the public hostname.
- [ ] Supabase login, logout, email confirmation and password reset work with production redirect URLs.
- [ ] A test user cannot access another user's documents or advocate matters.
- [ ] Admin and advocate permissions are checked on the backend, not only in the UI.
- [ ] Razorpay test-mode order, signature, webhook replay and failed-payment flows are verified.
- [ ] Private Storage upload, signed download and deletion are verified.
- [ ] Database backup and restore have been tested in staging.
- [ ] Privacy notice, terms, retention, deletion and incident-response processes have been reviewed.
- [ ] Independent security and legal review is complete before public launch.

## Limitations

This phase supplies Dockerfiles, a Compose topology, Caddy HTTPS routing, environment examples, a basic environment checker and a deployment runbook. It does not provision a VPS, DNS, Supabase, secrets manager, monitoring, backups, Redis, WAF, or CI/CD. No live cloud deployment, browser production build, migration against a live database, restore drill, payment transaction or penetration test has been performed.
