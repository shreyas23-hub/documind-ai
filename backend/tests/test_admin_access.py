from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from app.core.admin import require_platform_admin
from app.models.entities import AccountRole

def test_admin_role_is_accepted():
    require_platform_admin(SimpleNamespace(account_role=AccountRole.ADMIN))

def test_non_admin_is_rejected():
    with pytest.raises(HTTPException) as exc:
        require_platform_admin(SimpleNamespace(account_role=AccountRole.CITIZEN))
    assert exc.value.status_code == 403

def test_advocate_is_rejected():
    with pytest.raises(HTTPException) as exc:
        require_platform_admin(SimpleNamespace(account_role=AccountRole.ADVOCATE))
    assert exc.value.status_code == 403
