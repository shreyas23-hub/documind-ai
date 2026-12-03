from __future__ import annotations

import io
import re
import uuid
import zipfile
from datetime import datetime, timezone
from urllib.parse import quote

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_profile
from app.core.auth import AuthenticatedUser, require_user
from app.core.config import get_settings
from app.database.session import get_db
from app.models.entities import UserDocument, UserProfile
from app.core.document_validation import validate_document

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])

class DocumentItem(BaseModel):
    id: uuid.UUID
    original_filename: str
    mime_type: str
    size_bytes: int
    processing_status: str
    created_at: datetime | None


class SignedDocumentUrl(BaseModel):
    signed_url: str
    expires_in_seconds: int


def _storage_headers(user_token: str) -> dict[str, str]:
    settings = get_settings()
    return {
        "Authorization": f"Bearer {user_token}",
        "apikey": settings.supabase_anon_key,
        "Content-Type": "application/json",
    }


def _storage_url(path: str = "") -> str:
    settings = get_settings()
    base = settings.supabase_url.rstrip("/")
    bucket = quote(settings.document_bucket, safe="")
    return f"{base}/storage/v1/object/{bucket}/{path}" if path else f"{base}/storage/v1/object/{bucket}"



def _storage_error(response: httpx.Response) -> None:
    if response.is_error:
        # Do not relay storage internals or tokens to the client.
        raise HTTPException(502, "Private document storage request failed")


@router.post("", response_model=DocumentItem, status_code=status.HTTP_201_CREATED)
def upload_document(
    file: UploadFile = File(...),
    user: AuthenticatedUser = Depends(require_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if not profile.is_active:
        raise HTTPException(403, "Account disabled")
    content = file.file.read(settings.max_document_size_bytes + 1)
    if not content:
        raise HTTPException(400, "The file is empty")
    if len(content) > settings.max_document_size_bytes:
        raise HTTPException(413, f"File exceeds the {settings.max_document_size_bytes // (1024 * 1024)} MB limit")
    filename, mime_type = validate_document(file.filename or "", content)
    document_id = uuid.uuid4()
    # Random opaque storage key. Original filenames stay in private database metadata only.
    storage_key = f"{user.id}/{document_id}"
    headers = _storage_headers(user.access_token)
    headers.update({"Content-Type": mime_type, "x-upsert": "false"})
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(_storage_url(quote(storage_key, safe="/")), content=content, headers=headers)
            _storage_error(response)
    except httpx.HTTPError:
        raise HTTPException(502, "Could not reach private document storage")

    record = UserDocument(
        id=document_id,
        owner_id=user.id,
        storage_key=storage_key,
        original_filename=filename,
        mime_type=mime_type,
        size_bytes=len(content),
        processing_status="uploaded",
    )
    try:
        db.add(record)
        db.commit()
        db.refresh(record)
    except Exception:
        db.rollback()
        # Best-effort cleanup if metadata persistence fails.
        try:
            with httpx.Client(timeout=15.0) as client:
                client.delete(_storage_url(quote(storage_key, safe="/")), headers=_storage_headers(user.access_token))
        except httpx.HTTPError:
            pass
        raise HTTPException(500, "Document metadata could not be saved")
    return record


@router.get("", response_model=list[DocumentItem])
def list_documents(
    user: AuthenticatedUser = Depends(require_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(UserDocument).where(UserDocument.owner_id == user.id).order_by(UserDocument.created_at.desc()).limit(100)).all()
    return rows


@router.post("/{document_id}/signed-url", response_model=SignedDocumentUrl)
def create_document_signed_url(
    document_id: uuid.UUID,
    user: AuthenticatedUser = Depends(require_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    record = db.scalar(select(UserDocument).where(UserDocument.id == document_id, UserDocument.owner_id == user.id))
    if record is None:
        raise HTTPException(404, "Document not found")
    token = user.access_token
    try:
        with httpx.Client(timeout=15.0) as client:
            response = client.post(
                _storage_url(f"sign/{quote(record.storage_key, safe='/')}"),
                json={"expiresIn": 60},
                headers=_storage_headers(token),
            )
            _storage_error(response)
            payload = response.json()
    except (httpx.HTTPError, ValueError):
        raise HTTPException(502, "Could not create a temporary document link")
    signed = payload.get("signedURL") or payload.get("signedUrl")
    if not signed:
        raise HTTPException(502, "Storage did not return a temporary link")
    if signed.startswith("/"):
        signed = get_settings().supabase_url.rstrip("/") + signed
    return SignedDocumentUrl(signed_url=signed, expires_in_seconds=60)


@router.delete("/{document_id}", status_code=204)
def delete_document(
    document_id: uuid.UUID,
    user: AuthenticatedUser = Depends(require_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    record = db.scalar(select(UserDocument).where(UserDocument.id == document_id, UserDocument.owner_id == user.id))
    if record is None:
        raise HTTPException(404, "Document not found")
    token = user.access_token
    try:
        with httpx.Client(timeout=15.0) as client:
            response = client.delete(_storage_url(quote(record.storage_key, safe="/")), headers=_storage_headers(token))
            _storage_error(response)
    except httpx.HTTPError:
        raise HTTPException(502, "Could not delete the stored file")
    db.delete(record)
    db.commit()
    return None
