import hashlib
import hmac
from app.services.payments import PLANS, verify_checkout_signature, verify_webhook_signature

def test_checkout_signature_accepts_exact_payload():
    secret = "test-secret"
    order_id = "order_123"
    payment_id = "pay_123"
    signature = hmac.new(secret.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()
    assert verify_checkout_signature(order_id, payment_id, signature, secret)

def test_checkout_signature_rejects_tampering():
    assert not verify_checkout_signature("order_123", "pay_123", "0" * 64, "secret")

def test_webhook_signature_uses_raw_body():
    secret = "webhook-secret"
    body = b'{"event":"payment.captured"}'
    signature = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    assert verify_webhook_signature(body, signature, secret)
    assert not verify_webhook_signature(body + b" ", signature, secret)

def test_plan_amounts_are_server_defined_positive_paise():
    assert set(PLANS) == {"advocate_monthly", "advocate_annual"}
    assert all(p["amount_paise"] > 0 and p["currency"] == "INR" for p in PLANS.values())
