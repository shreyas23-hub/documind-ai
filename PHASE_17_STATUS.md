# DocuMind AI Phase 17: Admin Dashboard and Platform Management

## Added
- Admin-only platform overview metrics for users, advocate verification queue, pending legal acts and judgments, payment orders and active subscriptions.
- Paginated advocate listing and administrator-only advocate verification decisions.
- Self-review prevention for an administrator's own advocate profile.
- Audit log entry for each advocate verification decision.
- Read-only payment order monitoring without exposing provider credentials or payment secrets.
- Pending legal act and judgment queue overview, linking to source records and retaining the existing independent review endpoints.
- Paginated audit log viewer.
- Responsive frontend dashboard at `/admin`.
- Backend router at `/api/v1/admin`.

## Endpoints
- `GET /api/v1/admin/overview`
- `GET /api/v1/admin/advocates?status=pending|verified|rejected|all&limit=25&offset=0`
- `PATCH /api/v1/admin/advocates/{advocate_id}/verification`
- `GET /api/v1/admin/payments?limit=50&offset=0`
- `GET /api/v1/admin/reviews/pending?limit=50`
- `GET /api/v1/admin/audit-logs?limit=50&offset=0`

## Access and safety
- Every admin endpoint checks the authenticated user's database-backed `UserProfile.account_role` on the server. Hiding the frontend route is not used as an authorization control.
- No endpoint is provided to promote a user to administrator. Initial admin provisioning must be performed through a controlled, audited database operation by the project owner.
- Advocate verification is an operational status decision, not a guarantee of current Bar Council enrolment or legal standing. Credentials must be checked with the relevant authority before approval.
- The dashboard does not expose uploaded document contents, client case notes, Razorpay secrets or full payment payloads.
- Legal corpus and judgment decisions must be completed using their existing review endpoints after checking official source material. The dashboard only displays their pending queue.
- Payment data is read-only. Refunds, cancellation, chargebacks, tax invoices and automated reconciliation are not implemented.
- No dedicated abuse-report intake or incident-response workflow is implemented in this phase.

## Database
No new migration is required. Phase 17 uses the existing `user_profiles`, `audit_logs`, `legal_acts`, `case_law_judgments`, `payment_orders` and `subscriptions` tables from prior phases.

## Setup
1. Unzip the archive and configure backend and frontend environment variables as described in `README.md`.
2. Apply the existing Alembic migrations before starting the API: `cd backend && alembic upgrade head`.
3. Provision the first administrator through a trusted database operator after confirming the target Supabase Auth user UUID. Set only that user's `user_profiles.account_role` to `admin`. Do not expose an admin-promotion endpoint or put database credentials in the frontend.
4. Start backend and frontend as described in `README.md`.
5. Sign in using the provisioned admin account and open `/admin`.

## Verification status
The archive is checked for ZIP integrity and Python syntax. Automated tests are attempted in the build environment. No live Supabase, PostgreSQL, Razorpay, browser end-to-end, penetration, privacy or legal verification is implied by this package.
