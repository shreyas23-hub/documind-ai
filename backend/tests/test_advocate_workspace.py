from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from app.api.routes.advocate_workspace import require_verified_advocate
from app.models.entities import AccountRole, VerificationStatus


class FakeDB:
    def __init__(self, subscription=None):
        self.subscription = subscription

    def scalar(self, _statement):
        return self.subscription


def test_unverified_advocate_is_blocked_before_subscription_lookup():
    with pytest.raises(HTTPException) as exc:
        require_verified_advocate(SimpleNamespace(account_role=AccountRole.ADVOCATE, advocate_verification=VerificationStatus.PENDING), FakeDB())
    assert exc.value.status_code == 403


def test_citizen_is_blocked():
    with pytest.raises(HTTPException) as exc:
        require_verified_advocate(SimpleNamespace(account_role=AccountRole.CITIZEN, advocate_verification=VerificationStatus.VERIFIED), FakeDB())
    assert exc.value.status_code == 403


def test_verified_advocate_without_subscription_is_blocked():
    with pytest.raises(HTTPException) as exc:
        require_verified_advocate(SimpleNamespace(id="advocate-1", account_role=AccountRole.ADVOCATE, advocate_verification=VerificationStatus.VERIFIED), FakeDB())
    assert exc.value.status_code == 402


def test_verified_advocate_with_subscription_is_allowed():
    active = SimpleNamespace(current_period_end=datetime.now(timezone.utc) + timedelta(days=10))
    require_verified_advocate(SimpleNamespace(id="advocate-1", account_role=AccountRole.ADVOCATE, advocate_verification=VerificationStatus.VERIFIED), FakeDB(active))
