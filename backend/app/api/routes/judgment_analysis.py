from __future__ import annotations
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.auth import AuthenticatedUser, require_user
from app.database.session import get_db
from app.models.entities import CaseLawJudgment
from app.services.judgment_analysis import AnalysisNotConfigured, AnalysisProviderError, analyze_judgment

router = APIRouter(prefix="/api/v1/judgment-analysis", tags=["AI judgment analysis"])

@router.post("/{judgment_id}/analyze")
def analyze_verified_judgment(judgment_id: uuid.UUID, user: AuthenticatedUser = Depends(require_user), db: Session = Depends(get_db)):
    row = db.scalar(select(CaseLawJudgment).where(CaseLawJudgment.id == judgment_id, CaseLawJudgment.verification_status == "verified"))
    if row is None:
        raise HTTPException(404, "Verified judgment not found")
    try:
        analysis = analyze_judgment(row)
    except AnalysisNotConfigured as exc:
        raise HTTPException(503, str(exc)) from exc
    except AnalysisProviderError as exc:
        raise HTTPException(502, str(exc)) from exc
    return {
        "judgment": {"id": str(row.id), "case_title": row.case_title, "court": row.court_name,
                     "decision_date": row.decision_date.isoformat(), "citation": row.neutral_citation or row.reported_citation,
                     "source_url": row.source_url, "source_reference": row.source_reference,
                     "text_sha256": row.text_sha256},
        "analysis": analysis,
        "analysis_metadata": {"source_text_characters": len(row.judgment_text), "model_input_truncated": len(row.judgment_text) > 100000,
                               "notice": "AI-generated reading aid. Evidence quotes are checked for exact substring matches, but that does not prove the interpretation is correct. Verify the complete judgment and subsequent treatment."}
    }
