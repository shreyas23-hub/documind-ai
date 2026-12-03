from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.auth import AuthenticatedUser, require_user
from app.database.session import get_db
from app.models.entities import UserProfile

def get_current_profile(user: AuthenticatedUser = Depends(require_user), db: Session = Depends(get_db)) -> UserProfile:
    profile = db.get(UserProfile, user.id)
    if profile is None:
        raise HTTPException(status_code=404, detail="User profile not initialized")
    if not profile.is_active:
        raise HTTPException(status_code=403, detail="Account disabled")
    return profile
