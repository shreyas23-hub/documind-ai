from __future__ import annotations

from datetime import datetime, timezone
from urllib.parse import quote
import uuid

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_profile
from app.core.auth import AuthenticatedUser, require_user
from app.core.config import get_settings
from app.database.session import get_db
from app.models.entities import UserDocument, UserProfile
from app.services.document_intelligence import (
    extract_pdf,
    extract_docx,
    analyze_text,
    answer_from_document,
    encrypt_extraction,
    decrypt_extraction,
)
from app.api.routes.documents import _storage_headers, _storage_url

router = APIRouter(prefix="/api/v1/documents", tags=["document intelligence"])


class QuestionRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


class AnalysisResponse(BaseModel):
    document_id: uuid.UUID
    processing_status: str
    analysis: dict


def owned_document(document_id: uuid.UUID, user: AuthenticatedUser, db: Session) -> UserDocument:
    record = db.scalar(
        select(UserDocument).where(
            UserDocument.id == document_id,
            UserDocument.owner_id == user.id,
            UserDocument.processing_status != "deletion_pending",
        )
    )
    if record is None:
        raise HTTPException(404, "Document not found")
    return record


def get_extraction(record: UserDocument) -> tuple[str, list[dict]]:
    if not record.extracted_text:
        return "", []
    try:
        return decrypt_extraction(
            record.extracted_text,
            get_settings().document_text_encryption_key,
        )
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc


def _mark_failed(db: Session, document_id: uuid.UUID, owner_id: uuid.UUID) -> None:
    """Persist a truthful failed state without masking the original processing error."""
    try:
        db.rollback()
        record = db.scalar(
            select(UserDocument).where(
                UserDocument.id == document_id,
                UserDocument.owner_id == owner_id,
            )
        )
        if record is not None and not record.extracted_text:
            record.processing_status = "failed"
            db.commit()
    except Exception:
        db.rollback()


def _empty_analysis(record: UserDocument) -> dict:
    metadata = record.extraction_metadata or {}
    return {
        "summary": [],
        "dates": [],
        "legal_references": [],
        "character_count": 0,
        "page_count": metadata.get("page_count", 0),
        "note": (
            "No selectable text was found. This may be a scanned PDF. "
            "OCR is not enabled in this build."
        ),
        "citation_unit": metadata.get(
            "citation_unit",
            "page" if record.mime_type == "application/pdf" else "paragraph/table order",
        ),
    }


@router.post("/{document_id}/analyze", response_model=AnalysisResponse)
def analyze_document(
    document_id: uuid.UUID,
    user: AuthenticatedUser = Depends(require_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    record = owned_document(document_id, user, db)
    settings = get_settings()

    # Already-processed documents are decrypted and analyzed without another
    # storage download or duplicate extraction write.
    if record.extracted_text:
        extracted_text, pages = get_extraction(record)
        if not extracted_text:
            return AnalysisResponse(
                document_id=record.id,
                processing_status=record.processing_status,
                analysis=_empty_analysis(record),
            )
        return AnalysisResponse(
            document_id=record.id,
            processing_status=record.processing_status,
            analysis=analyze_text(extracted_text, pages),
        )

    # Persist the in-progress state before doing network or CPU work. A later
    # request can retry records left in this state after a worker interruption.
    record.processing_status = "processing"
    try:
        db.commit()
        db.refresh(record)
    except Exception as exc:
        db.rollback()
        raise HTTPException(500, "Could not update document processing status") from exc

    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.get(
                _storage_url(quote(record.storage_key, safe="/")),
                headers=_storage_headers(user.access_token),
            )
            if response.is_error:
                raise HTTPException(
                    502,
                    "Could not retrieve document from private storage",
                )
            content = response.content

        if record.mime_type == "application/pdf":
            extracted = extract_pdf(content)
        elif record.mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            extracted = extract_docx(content)
        else:
            raise HTTPException(415, "Unsupported stored document type")

        encrypted = encrypt_extraction(
            extracted.text,
            extracted.pages,
            settings.document_text_encryption_key,
        )

        record.extracted_text = encrypted
        record.extraction_metadata = {
            "page_count": extracted.page_count,
            "source_type": extracted.source_type,
            "citation_unit": (
                "page" if extracted.source_type == "pdf"
                else "paragraph/table order"
            ),
        }
        record.extracted_at = datetime.now(timezone.utc)
        record.processing_status = (
            "processed" if extracted.text.strip() else "no_text_detected"
        )
        db.commit()
        db.refresh(record)

    except ValueError as exc:
        _mark_failed(db, document_id, user.id)
        raise HTTPException(422, str(exc)) from exc
    except RuntimeError as exc:
        _mark_failed(db, document_id, user.id)
        raise HTTPException(503, str(exc)) from exc
    except HTTPException:
        _mark_failed(db, document_id, user.id)
        raise
    except httpx.HTTPError as exc:
        _mark_failed(db, document_id, user.id)
        raise HTTPException(
            502,
            "Could not reach private document storage",
        ) from exc
    except Exception as exc:
        _mark_failed(db, document_id, user.id)
        raise HTTPException(
            500,
            "Document processing failed. You can retry the analysis.",
        ) from exc

    if record.processing_status == "no_text_detected":
        return AnalysisResponse(
            document_id=record.id,
            processing_status=record.processing_status,
            analysis=_empty_analysis(record),
        )

    return AnalysisResponse(
        document_id=record.id,
        processing_status=record.processing_status,
        analysis=analyze_text(extracted.text, extracted.pages),
    )


@router.get("/{document_id}/analysis", response_model=AnalysisResponse)
def read_analysis(
    document_id: uuid.UUID,
    user: AuthenticatedUser = Depends(require_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    record = owned_document(document_id, user, db)
    if not record.extracted_text and record.processing_status != "no_text_detected":
        if record.processing_status == "processing":
            raise HTTPException(409, "Document processing is in progress. Retry shortly.")
        if record.processing_status == "failed":
            raise HTTPException(409, "Document processing failed. Call the analyze endpoint to retry.")
        raise HTTPException(409, "Document has not been processed. Call the analyze endpoint first.")

    extracted_text, pages = get_extraction(record)
    analysis = (
        analyze_text(extracted_text, pages)
        if extracted_text
        else _empty_analysis(record)
    )
    return AnalysisResponse(
        document_id=record.id,
        processing_status=record.processing_status,
        analysis=analysis,
    )


@router.post("/{document_id}/ask")
def ask_document(
    document_id: uuid.UUID,
    body: QuestionRequest,
    user: AuthenticatedUser = Depends(require_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    record = owned_document(document_id, user, db)
    extracted_text, pages = get_extraction(record)
    if not extracted_text:
        if record.processing_status == "failed":
            raise HTTPException(409, "Document processing failed. Analyze it again before asking questions.")
        if record.processing_status == "processing":
            raise HTTPException(409, "Document processing is in progress. Retry shortly.")
        raise HTTPException(
            409,
            "Process this document first. Scanned-document OCR is not available in this build.",
        )

    result = answer_from_document(body.question, pages)
    result["citation_unit"] = (record.extraction_metadata or {}).get(
        "citation_unit",
        "page or paragraph index",
    )
    return {"document_id": str(record.id), **result}
