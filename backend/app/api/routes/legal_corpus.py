from __future__ import annotations
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_profile
from app.core.auth import AuthenticatedUser, require_user
from app.database.session import get_db
from app.models.entities import LegalAct, LegalSection, LegalReviewEvent, UserProfile
from app.services.legal_corpus import section_digest

router = APIRouter(prefix="/api/v1/legal-corpus", tags=["verified Indian legal corpus"])

class SectionInput(BaseModel):
    section_number: str = Field(min_length=1, max_length=80)
    heading: str | None = Field(default=None, max_length=500)
    official_text: str = Field(min_length=1, max_length=50000)
    source_url: HttpUrl
    effective_from: datetime | None = None
    effective_until: datetime | None = None
    amendment_reference: str | None = Field(default=None, max_length=1000)

class ActSubmission(BaseModel):
    short_title: str = Field(min_length=2, max_length=255)
    official_title: str = Field(min_length=2, max_length=500)
    act_number: str | None = Field(default=None, max_length=80)
    source_url: HttpUrl
    source_reference: str = Field(min_length=4, max_length=1000)
    effective_from: datetime | None = None
    sections: list[SectionInput] = Field(min_length=1, max_length=300)

class ReviewRequest(BaseModel):
    decision: str = Field(pattern="^(verified|rejected)$")
    notes: str | None = Field(default=None, max_length=3000)
    source_url_checked: HttpUrl


def require_admin(profile: UserProfile):
    if getattr(profile.account_role, "value", profile.account_role) != "admin":
        raise HTTPException(403, "Legal corpus administration requires an administrator account")

@router.get("/search")
def search_verified_law(q: str = Query(min_length=2, max_length=200), limit: int = Query(10, ge=1, le=30), db: Session = Depends(get_db)):
    # Simple text search; only approved, India-jurisdiction rows are exposed.
    pattern = f"%{q}%"
    rows = db.execute(select(LegalSection, LegalAct).join(LegalAct, LegalSection.act_id == LegalAct.id).where(
        LegalAct.jurisdiction == "India", LegalAct.verification_status == "verified",
        LegalSection.verification_status == "verified",
        or_(LegalAct.short_title.ilike(pattern), LegalAct.official_title.ilike(pattern),
            LegalSection.section_number.ilike(pattern), LegalSection.heading.ilike(pattern),
            LegalSection.official_text.ilike(pattern))
    ).limit(limit)).all()
    return {"results": [{"act": a.official_title, "act_number": a.act_number,
        "section": s.section_number, "heading": s.heading, "text": s.official_text,
        "source_url": s.source_url, "effective_from": s.effective_from,
        "effective_until": s.effective_until, "amendment_reference": s.amendment_reference,
        "last_verified_at": s.last_verified_at, "text_sha256": s.text_sha256}
        for s, a in rows], "count": len(rows), "note": "Only reviewer-approved records are returned. Confirm legal wording against the Official Gazette."}

@router.post("/submissions", status_code=201)
def submit_act(payload: ActSubmission, user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_admin(profile)
    act = LegalAct(short_title=payload.short_title, official_title=payload.official_title,
        act_number=payload.act_number, jurisdiction="India", source_url=str(payload.source_url),
        effective_from=payload.effective_from, verification_status="pending",
        source_kind="official_gazette", source_reference=payload.source_reference,
        submitted_by=user.id)
    for item in payload.sections:
        section = LegalSection(section_number=item.section_number, heading=item.heading,
            official_text=item.official_text, source_url=str(item.source_url),
            effective_from=item.effective_from or payload.effective_from,
            effective_until=item.effective_until, verification_status="pending",
            source_kind="official_gazette", source_reference=payload.source_reference,
            amendment_reference=item.amendment_reference,
            text_sha256=section_digest(item.official_text),
            submitted_by=user.id)
        act.sections.append(section)
    db.add(act); db.commit(); db.refresh(act)
    return {"act_id": str(act.id), "status": "pending", "sections_submitted": len(act.sections),
        "message": "Submission stored as pending. It is not searchable by the public until an independent review is approved."}

@router.get("/pending")
def pending_records(user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_admin(profile)
    acts = db.scalars(select(LegalAct).where(LegalAct.verification_status == "pending").order_by(LegalAct.created_at)).all()
    return [{"id": str(a.id), "title": a.official_title, "source_url": a.source_url,
        "source_reference": a.source_reference, "submitted_by": str(a.submitted_by) if a.submitted_by else None,
        "sections": [{"id": str(s.id), "number": s.section_number, "heading": s.heading,
            "source_url": s.source_url, "sha256": s.text_sha256} for s in a.sections]}
        for a in acts]

@router.post("/acts/{act_id}/review")
def review_act(act_id: uuid.UUID, body: ReviewRequest, user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_admin(profile)
    act = db.scalar(select(LegalAct).where(LegalAct.id == act_id).with_for_update())
    if act is None: raise HTTPException(404, "Act submission not found")
    if act.verification_status != "pending": raise HTTPException(409, "Only pending submissions can be reviewed")
    if act.submitted_by == user.id: raise HTTPException(403, "Submitter cannot approve their own legal content")
    now = datetime.now(timezone.utc)
    act.verification_status = body.decision
    act.last_verified_at = now if body.decision == "verified" else None
    act.approved_by = user.id if body.decision == "verified" else None
    for section in act.sections:
        section.verification_status = body.decision
        section.last_verified_at = now if body.decision == "verified" else None
        section.approved_by = user.id if body.decision == "verified" else None
        db.add(LegalReviewEvent(reviewer_id=user.id, resource_type="section", resource_id=section.id,
            decision=body.decision, notes=body.notes, source_url_checked=str(body.source_url_checked)))
    db.add(LegalReviewEvent(reviewer_id=user.id, resource_type="act", resource_id=act.id,
        decision=body.decision, notes=body.notes, source_url_checked=str(body.source_url_checked)))
    db.commit()
    return {"act_id": str(act.id), "decision": body.decision, "reviewed_sections": len(act.sections),
        "message": "Approved records are now eligible for public search." if body.decision == "verified" else "Submission rejected."}
