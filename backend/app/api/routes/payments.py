import json
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_profile
from app.core.config import get_settings
from app.database.session import get_db
from app.models.entities import AccountRole, PaymentOrder, PaymentWebhookEvent, Subscription, UserProfile, VerificationStatus
from app.services.payments import PLANS, activate_subscription, create_gateway_order, fetch_gateway_payment, verify_checkout_signature, verify_webhook_signature

router = APIRouter(prefix="/api/v1/payments", tags=["payments"])

def require_verified_advocate(profile: UserProfile):
    if profile.account_role != AccountRole.ADVOCATE or profile.advocate_verification != VerificationStatus.VERIFIED:
        raise HTTPException(403, "Verified advocate account required for paid plans")

class OrderIn(BaseModel):
    plan_code: str = Field(min_length=3, max_length=80)

class VerifyIn(BaseModel):
    razorpay_order_id: str = Field(min_length=5, max_length=150)
    razorpay_payment_id: str = Field(min_length=5, max_length=150)
    razorpay_signature: str = Field(min_length=20, max_length=256)

@router.get("/plans")
def list_plans():
    return [{"code": code, "name": p["name"], "amount_paise": p["amount_paise"], "currency": p["currency"], "duration_days": p["duration_days"], "features": p["features"]} for code, p in PLANS.items()]

@router.get("/me")
def my_subscription(profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    row = db.scalar(select(Subscription).where(Subscription.owner_id == profile.id, Subscription.status == "active").order_by(Subscription.current_period_end.desc()))
    if not row or not row.current_period_end or row.current_period_end <= datetime.now(timezone.utc):
        return {"active": False, "plan_code": None, "current_period_end": None}
    return {"active": True, "plan_code": row.plan_code, "current_period_end": row.current_period_end.isoformat()}

@router.post("/orders", status_code=201)
async def create_order(body: OrderIn, profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_verified_advocate(profile)
    if body.plan_code not in PLANS:
        raise HTTPException(400, "Unknown plan")
    local_id = uuid.uuid4()
    gateway = await create_gateway_order(body.plan_code, str(local_id))
    plan = PLANS[body.plan_code]
    row = PaymentOrder(
        id=local_id, owner_id=profile.id, plan_code=body.plan_code,
        amount_paise=plan["amount_paise"], currency="INR",
        provider_order_id=gateway["id"], status="created",
    )
    db.add(row)
    db.commit()
    settings = get_settings()
    return {"order_id": gateway["id"], "amount": plan["amount_paise"], "currency": "INR", "key_id": settings.razorpay_key_id, "plan": plan["name"]}

@router.post("/verify")
async def verify_payment(body: VerifyIn, profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    settings = get_settings()
    if not settings.razorpay_key_secret:
        raise HTTPException(503, "Payment gateway is not configured")
    order = db.scalar(select(PaymentOrder).where(PaymentOrder.provider_order_id == body.razorpay_order_id, PaymentOrder.owner_id == profile.id).with_for_update())
    if not order:
        raise HTTPException(404, "Payment order not found")
    if order.status == "paid":
        return {"status": "paid", "message": "Payment was already verified"}
    if not verify_checkout_signature(body.razorpay_order_id, body.razorpay_payment_id, body.razorpay_signature, settings.razorpay_key_secret):
        raise HTTPException(400, "Invalid payment signature")
    provider_payment = await fetch_gateway_payment(body.razorpay_payment_id)
    if (provider_payment.get("order_id") != order.provider_order_id
            or provider_payment.get("amount") != order.amount_paise
            or provider_payment.get("currency") != order.currency
            or provider_payment.get("status") != "captured"):
        raise HTTPException(400, "Provider payment is not captured for this order")
    order.status = "paid"
    order.provider_payment_id = body.razorpay_payment_id
    order.paid_at = datetime.now(timezone.utc)
    activate_subscription(db, profile.id, order.plan_code)
    db.commit()
    return {"status": "paid", "message": "Subscription activated"}

@router.post("/webhook")
async def razorpay_webhook(request: Request, x_razorpay_signature: str | None = Header(default=None), x_razorpay_event_id: str | None = Header(default=None), db: Session = Depends(get_db)):
    settings = get_settings()
    if not settings.razorpay_webhook_secret:
        raise HTTPException(503, "Webhook is not configured")
    raw = await request.body()
    if not x_razorpay_signature or not verify_webhook_signature(raw, x_razorpay_signature, settings.razorpay_webhook_secret):
        raise HTTPException(400, "Invalid webhook signature")
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        raise HTTPException(400, "Invalid webhook JSON")
    event_id = x_razorpay_event_id or payload.get("id")
    event_type = payload.get("event", "unknown")
    if not event_id:
        raise HTTPException(400, "Missing webhook event ID")
    if db.scalar(select(PaymentWebhookEvent).where(PaymentWebhookEvent.provider_event_id == event_id)):
        return {"received": True, "duplicate": True}
    # Only capture events activate plans. Payment entity/order are cross-checked against our database.
    if event_type == "payment.captured":
        entity = payload.get("payload", {}).get("payment", {}).get("entity", {})
        payment_id = entity.get("id")
        order_id = entity.get("order_id")
        order = db.scalar(select(PaymentOrder).where(PaymentOrder.provider_order_id == order_id).with_for_update()) if order_id else None
        if order and order.status != "paid" and entity.get("status") == "captured" and entity.get("amount") == order.amount_paise and entity.get("currency") == order.currency:
            order.status = "paid"
            order.provider_payment_id = payment_id
            order.paid_at = datetime.now(timezone.utc)
            activate_subscription(db, order.owner_id, order.plan_code)
    db.add(PaymentWebhookEvent(provider_event_id=event_id, event_type=event_type))
    db.commit()
    return {"received": True, "duplicate": False}
