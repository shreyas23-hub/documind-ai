from __future__ import annotations
import uuid
from datetime import date, datetime, timezone
import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_profile
from app.core.auth import AuthenticatedUser, require_user
from app.core.config import get_settings
from app.database.session import get_db
from app.models.entities import LegalAct, LegalSection, LegalSectionEmbedding, LegalProvisionLink, UserProfile
from app.api.routes.legal_corpus import require_admin
from app.services.legal_research import section_text, digest, embed_texts, hybrid_search, EmbeddingNotConfigured

router = APIRouter(prefix="/api/v1/legal-research", tags=["legal research and semantic retrieval"])

class LinkSubmission(BaseModel):
    source_section_id: uuid.UUID
    target_section_id: uuid.UUID
    relationship_type: str = Field(pattern="^(historical_reference|amendment|repeal|procedural_relation|related)$")
    explanation: str = Field(min_length=10, max_length=3000)
    source_reference: str = Field(min_length=4, max_length=1500)

class LinkReview(BaseModel):
    decision: str = Field(pattern="^(verified|rejected)$")

@router.get("/search")
def search(q: str = Query(min_length=2, max_length=1000), limit: int = Query(10, ge=1, le=30), as_of: date | None = None, db: Session = Depends(get_db)):
    results, method = hybrid_search(db, q, limit, as_of)
    return {"query": q, "jurisdiction": "India", "as_of": as_of.isoformat() if as_of else None,
        "retrieval_method": method, "results": results, "count": len(results),
        "ranking": "BM25 lexical ranking fused with semantic cosine ranking using Reciprocal Rank Fusion (RRF) when indexed embeddings are available.",
        "notice": "Search relevance is not a legal conclusion. Verify the full provision and its commencement, amendments, exceptions and transitional rules in the cited official source."}

@router.post("/embeddings/index", status_code=202)
def index_embeddings(user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_admin(profile)
    settings = get_settings()
    if not settings.embedding_model or not settings.ai_api_key or not settings.ai_base_url:
        raise HTTPException(503, "Embedding provider is not configured. Set EMBEDDING_MODEL and backend AI credentials.")
    rows = db.execute(select(LegalSection, LegalAct).join(LegalAct, LegalSection.act_id == LegalAct.id).where(
        LegalSection.verification_status == "verified", LegalAct.verification_status == "verified", LegalAct.jurisdiction == "India")).all()
    pending = []
    for section, act in rows:
        content = section_text(section, act)
        current = db.get(LegalSectionEmbedding, section.id)
        if current is None or current.model_name != settings.embedding_model or current.content_sha256 != digest(content):
            pending.append((section, content))
    done = 0
    try:
        size = max(1, min(settings.embedding_batch_size, 64))
        for offset in range(0, len(pending), size):
            batch = pending[offset:offset + size]
            vectors = embed_texts([item[1] for item in batch])
            for (section, content), vector in zip(batch, vectors):
                db.merge(LegalSectionEmbedding(section_id=section.id, model_name=settings.embedding_model,
                    dimensions=len(vector), embedding=vector, content_sha256=digest(content)))
            db.commit()
            done += len(batch)
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        db.rollback()
        raise HTTPException(502, f"Embedding provider failed: {type(exc).__name__}") from exc
    return {"indexed_or_updated": done, "already_current": len(rows) - len(pending), "model": settings.embedding_model,
        "note": "Only reviewer-verified Indian legal sections were indexed. Re-run after legal text changes or model changes."}

@router.post("/provision-links", status_code=201)
def submit_link(body: LinkSubmission, user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_admin(profile)
    if body.source_section_id == body.target_section_id:
        raise HTTPException(422, "A provision cannot link to itself")
    source = db.get(LegalSection, body.source_section_id); target = db.get(LegalSection, body.target_section_id)
    if not source or not target:
        raise HTTPException(404, "Both legal sections must exist")
    row = LegalProvisionLink(source_section_id=source.id, target_section_id=target.id,
        relationship_type=body.relationship_type, explanation=body.explanation,
        source_reference=body.source_reference, verification_status="pending", created_by=user.id)
    db.add(row); db.commit(); db.refresh(row)
    return {"link_id": str(row.id), "status": "pending", "note": "Historical links are not treated as equivalent provisions or legal advice."}

@router.post("/provision-links/{link_id}/review")
def review_link(link_id: uuid.UUID, body: LinkReview, user: AuthenticatedUser = Depends(require_user), profile: UserProfile = Depends(get_current_profile), db: Session = Depends(get_db)):
    require_admin(profile)
    row = db.get(LegalProvisionLink, link_id)
    if not row: raise HTTPException(404, "Provision link not found")
    if row.verification_status != "pending": raise HTTPException(409, "Only pending links can be reviewed")
    if row.created_by == user.id: raise HTTPException(403, "Submitter cannot review their own link")
    row.verification_status = body.decision
    row.reviewed_by = user.id
    row.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    return {"link_id": str(row.id), "decision": body.decision}

@router.get("/provision-links")
def get_links(section_id: uuid.UUID, db: Session = Depends(get_db)):
    rows = db.scalars(select(LegalProvisionLink).where(
        ((LegalProvisionLink.source_section_id == section_id) | (LegalProvisionLink.target_section_id == section_id)),
        LegalProvisionLink.verification_status == "verified")).all()
    return [{"link_id": str(x.id), "source_section_id": str(x.source_section_id),
        "target_section_id": str(x.target_section_id), "relationship_type": x.relationship_type,
        "explanation": x.explanation, "source_reference": x.source_reference,
        "reviewed_at": x.reviewed_at.isoformat() if x.reviewed_at else None} for x in rows]
