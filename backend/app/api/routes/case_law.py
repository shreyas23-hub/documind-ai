from __future__ import annotations
import hashlib, uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_profile
from app.api.routes.legal_corpus import require_admin
from app.core.auth import AuthenticatedUser, require_user
from app.database.session import get_db
from app.models.entities import CaseLawJudgment, UserProfile

router = APIRouter(prefix="/api/v1/case-law", tags=["Indian case-law research"])

def text_digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

class JudgmentSubmission(BaseModel):
    court_name: str = Field(min_length=3, max_length=255)
    court_level: str = Field(pattern="^(supreme_court|high_court|district_court|tribunal)$")
    case_title: str = Field(min_length=5, max_length=700)
    neutral_citation: str | None = Field(default=None, max_length=160)
    reported_citation: str | None = Field(default=None, max_length=300)
    case_number: str | None = Field(default=None, max_length=200)
    decision_date: datetime
    bench: str | None = Field(default=None, max_length=500)
    judges: str | None = Field(default=None, max_length=3000)
    subject_tags: list[str] = Field(default_factory=list, max_length=30)
    headnote: str | None = Field(default=None, max_length=12000)
    judgment_text: str = Field(min_length=100, max_length=500000)
    source_url: HttpUrl
    source_reference: str = Field(min_length=4, max_length=1500)

class JudgmentReview(BaseModel):
    decision: str = Field(pattern="^(verified|rejected)$")
    notes: str | None = Field(default=None, max_length=3000)
    source_url_checked: HttpUrl

@router.get("/search")
def search_judgments(q: str = Query(min_length=2, max_length=1000), court: str | None = Query(default=None, max_length=255), court_level: str | None = Query(default=None, pattern="^(supreme_court|high_court|district_court|tribunal)$"), from_date: datetime | None = None, to_date: datetime | None = None, limit: int = Query(10, ge=1, le=30), db: Session = Depends(get_db)):
    stmt = select(CaseLawJudgment).where(CaseLawJudgment.verification_status == "verified")
    if court: stmt = stmt.where(CaseLawJudgment.court_name.ilike(f"%{court}%"))
    if court_level: stmt = stmt.where(CaseLawJudgment.court_level == court_level)
    if from_date: stmt = stmt.where(CaseLawJudgment.decision_date >= from_date)
    if to_date: stmt = stmt.where(CaseLawJudgment.decision_date <= to_date)
    pattern = f"%{q}%"
    stmt = stmt.where(or_(CaseLawJudgment.case_title.ilike(pattern), CaseLawJudgment.neutral_citation.ilike(pattern), CaseLawJudgment.reported_citation.ilike(pattern), CaseLawJudgment.case_number.ilike(pattern), CaseLawJudgment.judges.ilike(pattern), CaseLawJudgment.headnote.ilike(pattern), CaseLawJudgment.judgment_text.ilike(pattern))).order_by(CaseLawJudgment.decision_date.desc()).limit(limit)
    rows = db.scalars(stmt).all()
    return {"query": q, "count": len(rows), "results": [{"id": str(x.id), "court": x.court_name, "court_level": x.court_level, "case_title": x.case_title, "neutral_citation": x.neutral_citation, "reported_citation": x.reported_citation, "case_number": x.case_number, "decision_date": x.decision_date.isoformat(), "bench": x.bench, "judges": x.judges, "headnote": x.headnote, "excerpt": x.judgment_text[:5000], "source_url": x.source_url, "source_reference": x.source_reference, "text_sha256": x.text_sha256, "reviewed_at": x.reviewed_at.isoformat() if x.reviewed_at else None} for x in rows], "notice": "Search results are not precedents analysis or legal advice. Read the complete official judgment and check subsequent appeal, stay, reversal, overruling and distinguishing history."}

@router.post("/submissions", status_code=201)
def submit_judgment(body: JudgmentSubmission, user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_admin(profile)
    row = CaseLawJudgment(court_name=body.court_name, court_level=body.court_level, case_title=body.case_title, neutral_citation=body.neutral_citation, reported_citation=body.reported_citation, case_number=body.case_number, decision_date=body.decision_date, bench=body.bench, judges=body.judges, subject_tags=body.subject_tags, headnote=body.headnote, judgment_text=body.judgment_text, source_url=str(body.source_url), source_reference=body.source_reference, text_sha256=text_digest(body.judgment_text), verification_status="pending", submitted_by=user.id)
    db.add(row)
    try: db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(409, "Judgment could not be saved. Check for a duplicate court and neutral citation.") from exc
    db.refresh(row)
    return {"judgment_id": str(row.id), "status": row.verification_status, "message": "Pending independent source review. It is not available in public search until verified."}

@router.get("/pending")
def pending_judgments(user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_admin(profile)
    rows = db.scalars(select(CaseLawJudgment).where(CaseLawJudgment.verification_status == "pending").order_by(CaseLawJudgment.created_at)).all()
    return [{"id": str(x.id), "case_title": x.case_title, "court": x.court_name, "neutral_citation": x.neutral_citation, "decision_date": x.decision_date.isoformat(), "source_url": x.source_url, "source_reference": x.source_reference, "submitted_by": str(x.submitted_by), "text_sha256": x.text_sha256} for x in rows]

@router.post("/{judgment_id}/review")
def review_judgment(judgment_id: uuid.UUID, body: JudgmentReview, user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_admin(profile)
    row = db.scalar(select(CaseLawJudgment).where(CaseLawJudgment.id == judgment_id).with_for_update())
    if row is None: raise HTTPException(404, "Judgment submission not found")
    if row.verification_status != "pending": raise HTTPException(409, "Only pending judgments can be reviewed")
    if row.submitted_by == user.id: raise HTTPException(403, "Submitter cannot review their own judgment")
    row.verification_status = body.decision
    row.reviewed_by = user.id
    row.reviewed_at = datetime.now(timezone.utc)
    row.review_notes = body.notes
    db.commit()
    return {"judgment_id": str(row.id), "decision": row.verification_status, "reviewed_at": row.reviewed_at.isoformat()}

# Phase 25: judgment intelligence endpoints. These endpoints only expose independently
# verified records. Extracted citation strings are leads, not proof of precedent status.
from app.services.judgment_intelligence import (
    extract_citation_mentions,
    extract_paragraphs,
    judgment_search_score,
)


@router.get("/intelligence/search")
def intelligent_judgment_search(
    q: str = Query(min_length=2, max_length=1000),
    court: str | None = Query(default=None, max_length=255),
    court_level: str | None = Query(default=None, pattern="^(supreme_court|high_court|district_court|tribunal)$"),
    from_date: datetime | None = None,
    to_date: datetime | None = None,
    limit: int = Query(10, ge=1, le=30),
    db: Session = Depends(get_db),
):
    if from_date and to_date and from_date > to_date:
        raise HTTPException(422, "from_date must not be later than to_date")
    stmt = select(CaseLawJudgment).where(CaseLawJudgment.verification_status == "verified")
    if court:
        stmt = stmt.where(CaseLawJudgment.court_name.ilike(f"%{court}%"))
    if court_level:
        stmt = stmt.where(CaseLawJudgment.court_level == court_level)
    if from_date:
        stmt = stmt.where(CaseLawJudgment.decision_date >= from_date)
    if to_date:
        stmt = stmt.where(CaseLawJudgment.decision_date <= to_date)
    rows = db.scalars(stmt.order_by(CaseLawJudgment.decision_date.desc()).limit(500)).all()
    ranked = []
    for row in rows:
        score, matched = judgment_search_score(
            q, title=row.case_title, headnote=row.headnote,
            tags=row.subject_tags or [], judgment_text=row.judgment_text,
        )
        if score > 0:
            ranked.append((score, row, matched))
    ranked.sort(key=lambda item: (-item[0], -item[1].decision_date.timestamp(), item[1].case_title.casefold()))
    results = [{
        "id": str(row.id), "case_title": row.case_title, "court": row.court_name,
        "court_level": row.court_level, "decision_date": row.decision_date.isoformat(),
        "neutral_citation": row.neutral_citation, "reported_citation": row.reported_citation,
        "headnote": row.headnote, "subject_tags": row.subject_tags or [],
        "source_url": row.source_url, "source_reference": row.source_reference,
        "text_sha256": row.text_sha256, "relevance_score": score,
        "matched_terms": matched,
    } for score, row, matched in ranked[:limit]]
    return {"query": q, "count": len(results), "results": results,
            "ranking_method": "weighted_lexical_relevance_v1",
            "notice": "Relevance is topical only. It does not determine binding authority, current validity, or whether a judgment has been stayed, reversed, overruled or distinguished."}


@router.get("/{judgment_id}/paragraphs")
def judgment_paragraphs(judgment_id: uuid.UUID, db: Session = Depends(get_db)):
    row = db.scalar(select(CaseLawJudgment).where(
        CaseLawJudgment.id == judgment_id,
        CaseLawJudgment.verification_status == "verified",
    ))
    if row is None:
        raise HTTPException(404, "Verified judgment not found")
    return {"judgment_id": str(row.id), "case_title": row.case_title,
            "text_sha256": row.text_sha256, "paragraphs": extract_paragraphs(row.judgment_text),
            "notice": "Sequence numbers are generated from stored text and are not official paragraph numbers. Verify quotations against the original judgment."}


@router.get("/{judgment_id}/citation-mentions")
def judgment_citation_mentions(judgment_id: uuid.UUID, db: Session = Depends(get_db)):
    row = db.scalar(select(CaseLawJudgment).where(
        CaseLawJudgment.id == judgment_id,
        CaseLawJudgment.verification_status == "verified",
    ))
    if row is None:
        raise HTTPException(404, "Verified judgment not found")
    mentions = extract_citation_mentions(row.judgment_text)
    return {"judgment_id": str(row.id), "case_title": row.case_title,
            "count": len(mentions), "mentions": mentions,
            "notice": "Citation-shaped text is extracted automatically and is unverified. No precedent relationship, treatment or legal status is inferred."}


@router.get("/{judgment_id}/similar")
def similar_judgments(
    judgment_id: uuid.UUID,
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    source = db.scalar(select(CaseLawJudgment).where(
        CaseLawJudgment.id == judgment_id,
        CaseLawJudgment.verification_status == "verified",
    ))
    if source is None:
        raise HTTPException(404, "Verified judgment not found")
    rows = db.scalars(select(CaseLawJudgment).where(
        CaseLawJudgment.verification_status == "verified",
        CaseLawJudgment.id != source.id,
    ).order_by(CaseLawJudgment.decision_date.desc()).limit(500)).all()
    query = " ".join([source.case_title, source.headnote or "", " ".join(source.subject_tags or [])])
    ranked = []
    for row in rows:
        score, matched = judgment_search_score(
            query, title=row.case_title, headnote=row.headnote,
            tags=row.subject_tags or [], judgment_text=row.judgment_text,
        )
        if score > 0:
            ranked.append((score, row, matched))
    ranked.sort(key=lambda item: (-item[0], item[1].case_title))
    return {"source_judgment_id": str(source.id), "count": min(limit, len(ranked)),
            "results": [{"id": str(row.id), "case_title": row.case_title,
                         "court": row.court_name, "decision_date": row.decision_date.isoformat(),
                         "neutral_citation": row.neutral_citation, "source_url": row.source_url,
                         "relevance_score": score, "matched_terms": matched}
                        for score, row, matched in ranked[:limit]],
            "notice": "Similarity is based on text overlap, not legal similarity or precedential value. Each judgment must be independently reviewed."}
