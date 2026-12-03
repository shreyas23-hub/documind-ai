from __future__ import annotations
import uuid
from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_profile
from app.core.auth import AuthenticatedUser, require_user
from app.core.config import get_settings
from app.database.session import get_db
from app.models.entities import UserProfile
from app.services.legal_assistant import (
    retrieve_legal_sources, retrieve_document_sources, build_grounded_answer
)

router = APIRouter(prefix="/api/v1/legal-assistant", tags=["Indian legal assistant"])

class AskRequest(BaseModel):
    question: str = Field(min_length=5, max_length=3000)
    document_id: uuid.UUID | None = None
    send_document_to_ai: bool = False
    incident_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    language: str = Field(default="English", max_length=40)

@router.post("/ask")
def ask_legal_question(
    body: AskRequest,
    user: AuthenticatedUser = Depends(require_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if body.document_id and not body.send_document_to_ai:
        raise HTTPException(400, "Explicit consent is required before sending document excerpts to the configured AI provider")
    if body.send_document_to_ai and not body.document_id:
        raise HTTPException(400, "A document must be selected when document-sharing consent is provided")
    if not settings.document_text_encryption_key and body.document_id:
        raise HTTPException(503, "Document text encryption is not configured")
    incident_date = date.fromisoformat(body.incident_date) if body.incident_date else None
    legal = retrieve_legal_sources(db, body.question, as_of=incident_date)
    document = []
    if body.document_id:
        document = retrieve_document_sources(
            db, user.id, body.document_id, body.question,
            settings.document_text_encryption_key or ""
        )
        # Distinguish nonexistent/unowned documents from a document with no matching passages.
        if not document:
            from app.models.entities import UserDocument
            from sqlalchemy import select
            owned = db.scalar(select(UserDocument).where(
                UserDocument.id == body.document_id,
                UserDocument.owner_id == user.id
            ))
            if owned is None:
                raise HTTPException(404, "Document not found")
            if not owned.extracted_text:
                raise HTTPException(409, "Analyze the document before asking questions about it")
    sources = legal + document
    result = build_grounded_answer(
        body.question, sources, body.language, body.incident_date
    )
    return {
        **result,
        "jurisdiction": "India",
        "incident_date": body.incident_date,
        "source_count": len(sources),
        "legal_notice": "Only verified legal database records are considered legal sources. Uploaded documents are user-provided evidence, not verified statements of law.",
    }

@router.get("/languages")
def supported_answer_languages():
    return {"languages": [
        "English", "Hindi", "Kannada", "Tamil", "Telugu", "Malayalam",
        "Marathi", "Bengali", "Gujarati", "Punjabi", "Urdu", "Odia",
        "Assamese", "Konkani", "Manipuri", "Nepali", "Sanskrit",
    ], "note": "Model language quality varies. Verify legal terminology with a qualified translator or advocate."}
