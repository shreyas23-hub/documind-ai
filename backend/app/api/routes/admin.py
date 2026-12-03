from __future__ import annotations
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_profile
from app.core.admin import require_platform_admin
from app.core.auth import AuthenticatedUser, require_user
from app.database.session import get_db
from app.models.entities import (AccountRole, AuditLog, CaseLawJudgment, LegalAct,
    LegalSection, PaymentOrder, Subscription, UserProfile, VerificationStatus)

router = APIRouter(prefix="/api/v1/admin", tags=["platform administration"])


class VerificationUpdate(BaseModel):
    decision: str = Field(pattern="^(verified|rejected|pending)$")
    notes: str | None = Field(default=None, max_length=1500)

@router.get("/overview")
def overview(user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_platform_admin(profile)
    def count(model, *criteria):
        return db.scalar(select(func.count()).select_from(model).where(*criteria)) or 0
    return {
        "users_total": count(UserProfile),
        "citizens": count(UserProfile, UserProfile.account_role == AccountRole.CITIZEN),
        "advocates": count(UserProfile, UserProfile.account_role == AccountRole.ADVOCATE),
        "advocates_pending": count(UserProfile, UserProfile.account_role == AccountRole.ADVOCATE, UserProfile.advocate_verification == VerificationStatus.PENDING),
        "legal_acts_pending": count(LegalAct, LegalAct.verification_status == "pending"),
        "judgments_pending": count(CaseLawJudgment, CaseLawJudgment.verification_status == "pending"),
        "payment_orders": count(PaymentOrder),
        "payments_paid": count(PaymentOrder, PaymentOrder.status == "paid"),
        "subscriptions_active": count(Subscription, Subscription.status == "active", Subscription.current_period_end > datetime.now(timezone.utc)),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }

@router.get("/advocates")
def advocates(status: str = Query("pending", pattern="^(pending|verified|rejected|all)$"), limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0), user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_platform_admin(profile)
    stmt = select(UserProfile).where(UserProfile.account_role == AccountRole.ADVOCATE)
    if status != "all": stmt = stmt.where(UserProfile.advocate_verification == VerificationStatus(status))
    rows = db.scalars(stmt.order_by(UserProfile.created_at.desc()).offset(offset).limit(limit)).all()
    return [{"id": str(x.id), "display_name": x.display_name, "verification": x.advocate_verification.value, "active": x.is_active, "created_at": x.created_at.isoformat() if x.created_at else None} for x in rows]

@router.patch("/advocates/{advocate_id}/verification")
def update_advocate(advocate_id: uuid.UUID, body: VerificationUpdate, user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_platform_admin(profile)
    target = db.scalar(select(UserProfile).where(UserProfile.id == advocate_id).with_for_update())
    if target is None or target.account_role != AccountRole.ADVOCATE:
        raise HTTPException(404, "Advocate account not found")
    if target.id == user.id:
        raise HTTPException(403, "Administrators cannot review their own advocate account")
    previous = target.advocate_verification.value
    target.advocate_verification = VerificationStatus(body.decision)
    db.add(AuditLog(actor_id=user.id, action="advocate_verification_updated", resource_type="user_profile", resource_id=str(target.id), outcome="success", event_metadata={"previous": previous, "decision": body.decision, "notes": body.notes}))
    db.commit()
    return {"advocate_id": str(target.id), "previous": previous, "decision": body.decision}

@router.get("/payments")
def payments(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_platform_admin(profile)
    rows = db.scalars(select(PaymentOrder).order_by(PaymentOrder.created_at.desc()).offset(offset).limit(limit)).all()
    return [{"id": str(x.id), "owner_id": str(x.owner_id), "plan_code": x.plan_code, "amount_paise": x.amount_paise, "currency": x.currency, "status": x.status, "created_at": x.created_at.isoformat() if x.created_at else None, "paid_at": x.paid_at.isoformat() if x.paid_at else None} for x in rows]

@router.get("/reviews/pending")
def pending_reviews(limit: int = Query(50, ge=1, le=100), user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_platform_admin(profile)
    acts = db.scalars(select(LegalAct).where(LegalAct.verification_status == "pending").order_by(LegalAct.created_at).limit(limit)).all()
    judgments = db.scalars(select(CaseLawJudgment).where(CaseLawJudgment.verification_status == "pending").order_by(CaseLawJudgment.created_at).limit(limit)).all()
    return {"legal_acts": [{"id": str(x.id), "title": x.official_title, "source_url": x.source_url, "submitted_by": str(x.submitted_by)} for x in acts], "judgments": [{"id": str(x.id), "title": x.case_title, "court": x.court_name, "source_url": x.source_url, "submitted_by": str(x.submitted_by)} for x in judgments], "note": "Use the existing legal-corpus and case-law review endpoints to complete source verification."}

@router.get("/audit-logs")
def audit_logs(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_platform_admin(profile)
    rows = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).offset(offset).limit(limit)).all()
    return [{"id": str(x.id), "actor_id": str(x.actor_id) if x.actor_id else None, "action": x.action, "resource_type": x.resource_type, "resource_id": x.resource_id, "outcome": x.outcome, "metadata": x.event_metadata, "created_at": x.created_at.isoformat() if x.created_at else None} for x in rows]
