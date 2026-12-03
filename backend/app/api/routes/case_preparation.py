from __future__ import annotations

import uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_profile
from app.api.routes.intelligence import owned_document, get_extraction
from app.core.auth import AuthenticatedUser, require_user
from app.database.session import get_db
from app.models.entities import AuditLog, UserProfile
from app.services.case_preparation import (
    PreparationNotConfigured, PreparationProviderError, prepare_case_document,
)

router = APIRouter(prefix="/api/v1/documents", tags=["case preparation"])


class CasePreparationRequest(BaseModel):
    confirm_external_ai_processing: bool = False


@router.post("/{document_id}/case-preparation")
def create_case_preparation(
    document_id: uuid.UUID,
    body: CasePreparationRequest,
    user: AuthenticatedUser = Depends(require_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    if not body.confirm_external_ai_processing:
        raise HTTPException(400, "Explicit confirmation is required before sending document text to the configured AI provider")
    record = owned_document(document_id, user, db)
    extracted_text, pages = get_extraction(record)
    if not extracted_text or not pages:
        raise HTTPException(409, "Process this document first. Scanned-document OCR is not available.")
    try:
        result = prepare_case_document(str(record.id), record.original_filename, pages)
    except PreparationNotConfigured as exc:
        raise HTTPException(503, str(exc))
    except PreparationProviderError as exc:
        raise HTTPException(502, str(exc))
    db.add(AuditLog(
        actor_id=user.id,
        action="document_case_preparation_requested",
        resource_type="user_document",
        resource_id=str(record.id),
        outcome="success",
        event_metadata={"provider_used": True, "result_persisted": False},
    ))
    db.commit()
    return result
