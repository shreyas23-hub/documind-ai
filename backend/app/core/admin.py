from fastapi import HTTPException
from app.models.entities import AccountRole, UserProfile

def require_platform_admin(profile: UserProfile) -> None:
    if profile.account_role != AccountRole.ADMIN:
        raise HTTPException(status_code=403, detail="Platform administrator access required")
