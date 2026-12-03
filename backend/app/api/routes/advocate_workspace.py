from __future__ import annotations
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_profile
from app.core.auth import AuthenticatedUser
from app.database.session import get_db
from app.models.entities import AccountRole, AdvocateClient, AdvocateMatter, AdvocateHearing, AdvocateTask, UserProfile, VerificationStatus, Subscription

router = APIRouter(prefix="/api/v1/advocate-workspace", tags=["advocate workspace"])

def require_verified_advocate(profile: UserProfile, db: Session):
    if profile.account_role != AccountRole.ADVOCATE:
        raise HTTPException(403, "Advocate account required")
    if profile.advocate_verification != VerificationStatus.VERIFIED:
        raise HTTPException(403, "Advocate verification is required before using the professional workspace")
    active_plan = db.scalar(select(Subscription).where(
        Subscription.owner_id == profile.id,
        Subscription.status == "active",
        Subscription.current_period_end > datetime.now(timezone.utc),
    ).order_by(Subscription.current_period_end.desc()))
    if active_plan is None:
        raise HTTPException(402, "An active advocate subscription is required. Visit /subscription to choose a plan.")

class ClientIn(BaseModel):
    client_name: str = Field(min_length=2, max_length=160)
    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=30)
    reference_code: str | None = Field(default=None, max_length=80)
    notes: str | None = Field(default=None, max_length=2000)
class MatterIn(BaseModel):
    title: str = Field(min_length=3, max_length=240)
    client_id: uuid.UUID | None = None
    court_name: str | None = Field(default=None, max_length=255)
    case_number: str | None = Field(default=None, max_length=120)
    matter_type: str | None = Field(default=None, max_length=100)
    status: str = Field(default="open", pattern="^(open|pending|closed|archived)$")
    summary: str | None = Field(default=None, max_length=5000)
class HearingIn(BaseModel):
    matter_id: uuid.UUID
    hearing_at: datetime
    court_room: str | None = Field(default=None, max_length=120)
    purpose: str | None = Field(default=None, max_length=500)
class TaskIn(BaseModel):
    title: str = Field(min_length=2, max_length=240)
    matter_id: uuid.UUID | None = None
    due_at: datetime | None = None

@router.get("/overview")
def overview(user: AuthenticatedUser, profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_verified_advocate(profile, db)
    return {"clients": db.scalar(select(__import__('sqlalchemy').func.count()).select_from(AdvocateClient).where(AdvocateClient.advocate_id==user.id)) or 0,
            "matters": db.scalar(select(__import__('sqlalchemy').func.count()).select_from(AdvocateMatter).where(AdvocateMatter.advocate_id==user.id)) or 0,
            "hearings": db.scalar(select(__import__('sqlalchemy').func.count()).select_from(AdvocateHearing).where(AdvocateHearing.advocate_id==user.id)) or 0,
            "open_tasks": db.scalar(select(__import__('sqlalchemy').func.count()).select_from(AdvocateTask).where(AdvocateTask.advocate_id==user.id, AdvocateTask.status=="open")) or 0}

@router.get("/clients")
def list_clients(user: AuthenticatedUser, profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_verified_advocate(profile, db)
    rows=db.scalars(select(AdvocateClient).where(AdvocateClient.advocate_id==user.id).order_by(AdvocateClient.created_at.desc())).all()
    return [{"id":str(x.id),"client_name":x.client_name,"email":x.email,"phone":x.phone,"reference_code":x.reference_code,"notes":x.notes} for x in rows]

@router.post("/clients", status_code=201)
def create_client(body: ClientIn, user: AuthenticatedUser, profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_verified_advocate(profile, db); row=AdvocateClient(advocate_id=user.id,**body.model_dump()); db.add(row); db.commit(); db.refresh(row); return {"id":str(row.id),"client_name":row.client_name}

@router.get("/matters")
def list_matters(user: AuthenticatedUser, profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_verified_advocate(profile, db)
    rows=db.scalars(select(AdvocateMatter).where(AdvocateMatter.advocate_id==user.id).order_by(AdvocateMatter.updated_at.desc())).all()
    return [{"id":str(x.id),"title":x.title,"client_id":str(x.client_id) if x.client_id else None,"court_name":x.court_name,"case_number":x.case_number,"matter_type":x.matter_type,"status":x.status,"summary":x.summary} for x in rows]

@router.post("/matters", status_code=201)
def create_matter(body: MatterIn, user: AuthenticatedUser, profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_verified_advocate(profile, db)
    if body.client_id and db.scalar(select(AdvocateClient.id).where(AdvocateClient.id==body.client_id, AdvocateClient.advocate_id==user.id)) is None: raise HTTPException(404,"Client not found")
    row=AdvocateMatter(advocate_id=user.id,**body.model_dump()); db.add(row); db.commit(); db.refresh(row); return {"id":str(row.id),"title":row.title,"status":row.status}

@router.post("/hearings", status_code=201)
def create_hearing(body: HearingIn, user: AuthenticatedUser, profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_verified_advocate(profile, db)
    if db.scalar(select(AdvocateMatter.id).where(AdvocateMatter.id==body.matter_id,AdvocateMatter.advocate_id==user.id)) is None: raise HTTPException(404,"Matter not found")
    row=AdvocateHearing(advocate_id=user.id,**body.model_dump()); db.add(row); db.commit(); db.refresh(row); return {"id":str(row.id),"hearing_at":row.hearing_at.isoformat()}

@router.get("/hearings")
def list_hearings(user: AuthenticatedUser, profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_verified_advocate(profile, db)
    rows=db.scalars(select(AdvocateHearing).where(AdvocateHearing.advocate_id==user.id).order_by(AdvocateHearing.hearing_at)).all()
    return [{"id":str(x.id),"matter_id":str(x.matter_id),"hearing_at":x.hearing_at.isoformat(),"court_room":x.court_room,"purpose":x.purpose,"outcome_note":x.outcome_note} for x in rows]

@router.post("/tasks", status_code=201)
def create_task(body: TaskIn, user: AuthenticatedUser, profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_verified_advocate(profile, db)
    if body.matter_id and db.scalar(select(AdvocateMatter.id).where(AdvocateMatter.id==body.matter_id,AdvocateMatter.advocate_id==user.id)) is None: raise HTTPException(404,"Matter not found")
    row=AdvocateTask(advocate_id=user.id,**body.model_dump()); db.add(row); db.commit(); db.refresh(row); return {"id":str(row.id),"title":row.title,"status":row.status}

@router.get("/tasks")
def list_tasks(user: AuthenticatedUser, profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_verified_advocate(profile, db)
    rows=db.scalars(select(AdvocateTask).where(AdvocateTask.advocate_id==user.id).order_by(AdvocateTask.due_at)).all()
    return [{"id":str(x.id),"title":x.title,"matter_id":str(x.matter_id) if x.matter_id else None,"due_at":x.due_at.isoformat() if x.due_at else None,"status":x.status} for x in rows]

@router.patch("/tasks/{task_id}/complete")
def complete_task(task_id: uuid.UUID, user: AuthenticatedUser, profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_verified_advocate(profile, db); row=db.scalar(select(AdvocateTask).where(AdvocateTask.id==task_id,AdvocateTask.advocate_id==user.id).with_for_update())
    if row is None: raise HTTPException(404,"Task not found")
    row.status="completed"; db.commit(); return {"id":str(row.id),"status":row.status}
