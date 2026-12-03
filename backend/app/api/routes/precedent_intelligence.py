from __future__ import annotations
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, HttpUrl, model_validator
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, aliased
from app.api.deps import get_current_profile
from app.api.routes.legal_corpus import require_admin
from app.core.auth import AuthenticatedUser, require_user
from app.database.session import get_db
from app.models.entities import CaseLawJudgment, PrecedentTreatment, UserProfile
from app.services.precedent_intelligence import summarize_treatment_status

router = APIRouter(prefix="/api/v1/precedents", tags=["precedent and citation intelligence"])
TREATMENTS = {"followed", "considered", "distinguished", "overruled", "reversed", "stayed", "affirmed"}

class TreatmentSubmission(BaseModel):
    source_judgment_id: uuid.UUID = Field(description="Later judgment containing the treatment")
    target_judgment_id: uuid.UUID = Field(description="Earlier judgment being treated")
    treatment_type: str = Field(pattern="^(followed|considered|distinguished|overruled|reversed|stayed|affirmed)$")
    evidence_quote: str = Field(min_length=20, max_length=5000)
    source_url: HttpUrl
    source_reference: str = Field(min_length=4, max_length=1500)

    @model_validator(mode="after")
    def distinct_judgments(self):
        if self.source_judgment_id == self.target_judgment_id:
            raise ValueError("Source and target judgments must be different")
        return self

class TreatmentReview(BaseModel):
    decision: str = Field(pattern="^(verified|rejected)$")
    notes: str | None = Field(default=None, max_length=3000)
    source_url_checked: HttpUrl

@router.post("/submissions", status_code=201)
def submit_treatment(body: TreatmentSubmission, user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_admin(profile)
    ids = {body.source_judgment_id, body.target_judgment_id}
    rows = db.scalars(select(CaseLawJudgment).where(CaseLawJudgment.id.in_(ids), CaseLawJudgment.verification_status == "verified")).all()
    if len(rows) != 2:
        raise HTTPException(404, "Both source and target must be independently verified judgments")
    row = PrecedentTreatment(source_judgment_id=body.source_judgment_id, target_judgment_id=body.target_judgment_id, treatment_type=body.treatment_type, evidence_quote=body.evidence_quote, source_url=str(body.source_url), source_reference=body.source_reference, submitted_by=user.id, verification_status="pending")
    db.add(row)
    try:
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(409, "Duplicate or invalid treatment evidence") from exc
    db.refresh(row)
    return {"id": str(row.id), "verification_status": row.verification_status, "notice": "Treatment is pending independent review and is not used in public status summaries."}

@router.get("/pending")
def pending_treatments(user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_admin(profile)
    rows = db.scalars(select(PrecedentTreatment).where(PrecedentTreatment.verification_status == "pending").order_by(PrecedentTreatment.created_at)).all()
    return [{"id": str(x.id), "source_judgment_id": str(x.source_judgment_id), "target_judgment_id": str(x.target_judgment_id), "treatment_type": x.treatment_type, "evidence_quote": x.evidence_quote, "source_url": x.source_url, "source_reference": x.source_reference, "submitted_by": str(x.submitted_by)} for x in rows]

@router.post("/{treatment_id}/review")
def review_treatment(treatment_id: uuid.UUID, body: TreatmentReview, user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_admin(profile)
    row = db.scalar(select(PrecedentTreatment).where(PrecedentTreatment.id == treatment_id).with_for_update())
    if row is None:
        raise HTTPException(404, "Treatment submission not found")
    if row.verification_status != "pending":
        raise HTTPException(409, "Only pending treatment submissions can be reviewed")
    if row.submitted_by == user.id:
        raise HTTPException(403, "Submitter cannot review their own treatment evidence")
    row.verification_status = body.decision
    row.reviewed_by = user.id
    row.reviewed_at = datetime.now(timezone.utc)
    row.reviewed_source_url = str(body.source_url_checked)
    row.review_notes = body.notes
    db.commit()
    return {"id": str(row.id), "decision": row.verification_status, "reviewed_at": row.reviewed_at.isoformat(), "reviewed_source_url": row.reviewed_source_url}

@router.get("/judgments/{judgment_id}/history")
def treatment_history(judgment_id: uuid.UUID, db: Session = Depends(get_db)):
    target = db.scalar(select(CaseLawJudgment).where(CaseLawJudgment.id == judgment_id, CaseLawJudgment.verification_status == "verified"))
    if target is None:
        raise HTTPException(404, "Verified judgment not found")
    source = aliased(CaseLawJudgment)
    rows = db.execute(select(PrecedentTreatment, source).join(source, source.id == PrecedentTreatment.source_judgment_id).where(PrecedentTreatment.target_judgment_id == judgment_id, PrecedentTreatment.verification_status == "verified", source.verification_status == "verified").order_by(source.decision_date.desc())).all()
    events = [{"id": str(t.id), "treatment": t.treatment_type, "source_judgment": s.case_title, "source_judgment_id": str(s.id), "source_court": s.court_name, "source_decision_date": s.decision_date.isoformat(), "evidence_quote": t.evidence_quote, "source_url": t.source_url, "source_reference": t.source_reference, "reviewed_at": t.reviewed_at.isoformat() if t.reviewed_at else None} for t, s in rows]
    status = summarize_treatment_status(event["treatment"] for event in events)
    return {"judgment": {"id": str(target.id), "case_title": target.case_title, "court": target.court_name, "decision_date": target.decision_date.isoformat(), "neutral_citation": target.neutral_citation}, "treatment_status": status, "event_count": len(events), "events": events, "notice": "This is a record of independently reviewed entries in this platform, not a complete citator. Absence of an event does not mean good law. Conflicts, appeal history, stays and subsequent proceedings require qualified legal review."}

@router.get("/citations/resolve")
def resolve_citation(q: str = Query(min_length=3, max_length=300), db: Session = Depends(get_db)):
    pattern = f"%{q.strip()}%"
    rows = db.scalars(select(CaseLawJudgment).where(CaseLawJudgment.verification_status == "verified", or_(CaseLawJudgment.neutral_citation.ilike(pattern), CaseLawJudgment.reported_citation.ilike(pattern), CaseLawJudgment.case_title.ilike(pattern))).order_by(CaseLawJudgment.decision_date.desc()).limit(20)).all()
    return {"query": q, "count": len(rows), "matches": [{"judgment_id": str(x.id), "case_title": x.case_title, "court": x.court_name, "court_level": x.court_level, "decision_date": x.decision_date.isoformat(), "neutral_citation": x.neutral_citation, "reported_citation": x.reported_citation, "source_url": x.source_url, "text_sha256": x.text_sha256} for x in rows], "resolution": "matched_verified_record" if rows else "no_verified_match", "notice": "A match confirms only that a verified record with similar citation or title text exists in this database. It does not validate citation formatting, quotation accuracy, legal relevance or precedential status."}
