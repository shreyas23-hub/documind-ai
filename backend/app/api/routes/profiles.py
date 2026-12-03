from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import get_current_profile
from app.core.auth import AuthenticatedUser, require_user
from app.database.session import get_db
from app.models.entities import AccountRole, UserProfile
from app.schemas.profile import ProfileBootstrap, ProfileRead, ProfileUpdate

router = APIRouter(prefix="/api/v1/profile", tags=["profile"])

@router.post("/bootstrap", response_model=ProfileRead)
def bootstrap_profile(payload: ProfileBootstrap, user: AuthenticatedUser = Depends(require_user), db: Session = Depends(get_db)):
    profile = db.get(UserProfile, user.id)
    if profile is None:
        profile = UserProfile(id=user.id, display_name=payload.display_name, account_role=AccountRole.CITIZEN)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    if not profile.is_active:
        raise HTTPException(status_code=403, detail="Account disabled")
    return profile

@router.get("/me", response_model=ProfileRead)
def read_my_profile(profile: UserProfile = Depends(get_current_profile)):
    return profile

@router.patch("/me", response_model=ProfileRead)
def update_my_profile(payload: ProfileUpdate, user: AuthenticatedUser = Depends(require_user), db: Session = Depends(get_db)):
    profile = db.get(UserProfile, user.id)
    if profile is None or not profile.is_active:
        raise HTTPException(status_code=404, detail="Profile not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return profile
