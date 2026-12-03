# Phase 16: Payments and advocate subscriptions

## Implemented
- Server-defined INR prepaid plans: monthly (30 days) and annual (365 days).
- Razorpay order creation using backend credentials and server-controlled amount.
- Checkout signature verification using HMAC-SHA256, followed by a server-to-server provider lookup confirming captured status, order ID, amount and currency.
- Webhook signature verification against the exact raw request body.
- Webhook event ID deduplication.
- Payment-order records and subscription activation.
- Subscription status endpoint and a frontend `/subscription` page.
- Paid plans are restricted to independently verified advocate accounts.
- Advocate Workspace endpoints require an active, unexpired subscription in addition to advocate verification.
- Citizen-facing legal information remains free.

## API
- `GET /api/v1/payments/plans`
- `GET /api/v1/payments/me`
- `POST /api/v1/payments/orders`
- `POST /api/v1/payments/verify`
- `POST /api/v1/payments/webhook`

## Setup
Apply migrations with `alembic upgrade head`. Set `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, and `RAZORPAY_WEBHOOK_SECRET` in the backend environment. Register `/api/v1/payments/webhook` in the Razorpay dashboard and subscribe to `payment.captured`. Use Razorpay test mode first.

## Important design notes
- Prices and currency are server controlled; the client cannot submit an amount.
- Checkout signatures and webhook signatures are verified with constant-time comparison.
- Webhook processing is idempotent by provider event ID.
- A successful order only activates the plan after a verified signature or a valid captured-payment webhook.
- The current plans are prepaid fixed-duration access. They are not automatic recurring subscriptions, and no renewal is charged automatically.
- The Advocate Workspace is subscription-gated. The advanced legal research and document preparation endpoints are not yet comprehensively feature-gated; do not assume every listed plan feature is enforced.
- Configure refund, cancellation, tax/GST, invoice numbering, customer support and applicable consumer-law disclosures before commercial launch.
- The webhook implementation should be load-tested and reviewed for concurrent event races before production. Configure TLS and a strict gateway webhook secret.

## Verification status
Source syntax and unit tests for signature helpers are checked in this phase package. Live Razorpay test-mode payment, webhook delivery, database migration, frontend production build, tax/invoice compliance and security audit have not been performed. Do not use real payments until those checks pass.
