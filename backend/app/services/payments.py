import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from typing import Any
import httpx
from fastapi import HTTPException
from app.core.config import get_settings

# Prices are configured on the server. Never accept amount/currency from the browser.
PLANS = {
    "advocate_monthly": {
        "name": "Advocate Monthly",
        "amount_paise": 49900,
        "currency": "INR",
        "duration_days": 30,
        "features": ["advocate_workspace", "advanced_research", "document_case_preparation"],
    },
    "advocate_annual": {
        "name": "Advocate Annual",
        "amount_paise": 499900,
        "currency": "INR",
        "duration_days": 365,
        "features": ["advocate_workspace", "advanced_research", "document_case_preparation"],
    },
}

def verify_checkout_signature(order_id: str, payment_id: str, signature: str, secret: str) -> bool:
    message = f"{order_id}|{payment_id}".encode()
    expected = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

def verify_webhook_signature(raw_body: bytes, signature: str, secret: str) -> bool:
    expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

async def create_gateway_order(plan_code: str, receipt: str) -> dict[str, Any]:
    settings = get_settings()
    plan = PLANS.get(plan_code)
    if not plan:
        raise HTTPException(400, "Unknown subscription plan")
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        raise HTTPException(503, "Payment gateway is not configured")
    payload = {
        "amount": plan["amount_paise"],
        "currency": plan["currency"],
        "receipt": receipt[:40],
        "notes": {"plan_code": plan_code},
    }
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                f"{settings.razorpay_api_base.rstrip('/')}/orders",
                json=payload,
                auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
            )
        response.raise_for_status()
        data = response.json()
        if not data.get("id") or data.get("amount") != plan["amount_paise"] or data.get("currency") != "INR":
            raise HTTPException(502, "Payment provider returned an unexpected order")
        return data
    except httpx.HTTPError:
        raise HTTPException(502, "Could not create payment order")

def activate_subscription(db, owner_id, plan_code: str):
    from sqlalchemy import select
    from app.models.entities import Subscription
    plan = PLANS[plan_code]
    now = datetime.now(timezone.utc)
    current = db.scalar(
        select(Subscription)
        .where(Subscription.owner_id == owner_id, Subscription.status == "active")
        .order_by(Subscription.current_period_end.desc())
        .with_for_update()
    )
    start = current.current_period_end if current and current.current_period_end and current.current_period_end > now else now
    if current:
        current.status = "expired"
    row = Subscription(
        owner_id=owner_id,
        provider="razorpay",
        plan_code=plan_code,
        status="active",
        current_period_end=start + timedelta(days=plan["duration_days"]),
    )
    db.add(row)
    return row


async def fetch_gateway_payment(payment_id: str) -> dict[str, Any]:
    settings = get_settings()
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        raise HTTPException(503, "Payment gateway is not configured")
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(
                f"{settings.razorpay_api_base.rstrip('/')}/payments/{payment_id}",
                auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
            )
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError:
        raise HTTPException(502, "Could not verify payment with provider")
