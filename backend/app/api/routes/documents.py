from __future__ import annotations

import uuid
from datetime import datetime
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
from app.models.entities import StorageCleanupTask, UserDocument, UserProfile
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
        raise HTTPException(502, "Private document storage request failed")


def _cleanup_key_belongs_to_owner(storage_key: str, owner_id: uuid.UUID) -> bool:
    """Only allow cleanup of objects in the authenticated owner's namespace."""
    return storage_key.startswith(f"{owner_id}/")


def _delete_storage_object(storage_key: str, user_token: str) -> None:
    """Delete is idempotent for missing objects; provider details stay private."""
    with httpx.Client(timeout=15.0) as client:
        response = client.delete(
            _storage_url(quote(storage_key, safe="/")),
            headers=_storage_headers(user_token),
        )
    if response.status_code == 404:
        return
    _storage_error(response)


def _record_cleanup_task(
    db: Session,
    owner_id: uuid.UUID,
    storage_key: str,
) -> StorageCleanupTask | None:
    """Persist a durable cleanup task after an upload metadata failure."""
    try:
        task = db.scalar(
            select(StorageCleanupTask).where(
                StorageCleanupTask.storage_key == storage_key,
                StorageCleanupTask.operation == "delete_object",
            )
        )
        if task is None:
            task = StorageCleanupTask(
                owner_id=owner_id,
                storage_key=storage_key,
                operation="delete_object",
                status="pending",
                attempts=0,
            )
            db.add(task)
        db.commit()
        db.refresh(task)
        return task
    except Exception:
        db.rollback()
        return None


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
    storage_key = f"{user.id}/{document_id}"
    headers = _storage_headers(user.access_token)
    headers.update({"Content-Type": mime_type, "x-upsert": "false"})

    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(
                _storage_url(quote(storage_key, safe="/")),
                content=content,
                headers=headers,
            )
            _storage_error(response)
    except httpx.HTTPError as exc:
        raise HTTPException(502, "Could not reach private document storage") from exc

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
    except Exception as exc:
        db.rollback()
        # Keep a durable cleanup record before attempting best-effort deletion.
        task = _record_cleanup_task(db, user.id, storage_key)
        if task is not None:
            try:
                _delete_storage_object(storage_key, user.access_token)
                task.status = "completed"
                task.attempts += 1
                task.last_error_code = None
                db.commit()
            except Exception:
                db.rollback()
                task = db.scalar(
                    select(StorageCleanupTask).where(
                        StorageCleanupTask.storage_key == storage_key,
                        StorageCleanupTask.operation == "delete_object",
                    )
                )
                if task is not None:
                    task.status = "pending"
                    task.attempts += 1
                    task.last_error_code = "storage_delete_failed"
                    db.commit()
        raise HTTPException(
            500,
            "Document metadata could not be saved. Storage cleanup was recorded when possible.",
        ) from exc

    return record


@router.get("", response_model=list[DocumentItem])
def list_documents(
    user: AuthenticatedUser = Depends(require_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(UserDocument)
        .where(UserDocument.owner_id == user.id)
        .order_by(UserDocument.created_at.desc())
        .limit(100)
    ).all()
    return rows


@router.post("/{document_id}/signed-url", response_model=SignedDocumentUrl)
def create_document_signed_url(
    document_id: uuid.UUID,
    user: AuthenticatedUser = Depends(require_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    record = db.scalar(
        select(UserDocument).where(
            UserDocument.id == document_id,
            UserDocument.owner_id == user.id,
        )
    )
    if record is None or record.processing_status == "deletion_pending":
        raise HTTPException(404, "Document not found")

    try:
        with httpx.Client(timeout=15.0) as client:
            response = client.post(
                _storage_url(f"sign/{quote(record.storage_key, safe='/')}"),
                json={"expiresIn": 60},
                headers=_storage_headers(user.access_token),
            )
            _storage_error(response)
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(502, "Could not create a temporary document link") from exc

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
    record = db.scalar(
        select(UserDocument).where(
            UserDocument.id == document_id,
            UserDocument.owner_id == user.id,
        )
    )
    if record is None:
        raise HTTPException(404, "Document not found")

    # Persist intent first. If storage or the following DB commit fails, the
    # record remains hidden from normal reads and this endpoint can be retried.
    if record.processing_status != "deletion_pending":
        record.processing_status = "deletion_pending"
        try:
            db.commit()
            db.refresh(record)
        except Exception as exc:
            db.rollback()
            raise HTTPException(500, "Could not start document deletion") from exc

    try:
        _delete_storage_object(record.storage_key, user.access_token)
    except (httpx.HTTPError, HTTPException) as exc:
        db.rollback()
        raise HTTPException(
            502,
            "Document deletion is pending. Retry the delete operation.",
        ) from exc

    try:
        db.delete(record)
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            503,
            "The stored file was deleted, but metadata cleanup is pending. Retry deletion.",
        ) from exc

    return None


@router.post("/cleanup/retry")
def retry_pending_storage_cleanup(
    user: AuthenticatedUser = Depends(require_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    """Let an authenticated owner retry their own pending object cleanup tasks."""
    tasks = db.scalars(
        select(StorageCleanupTask)
        .where(
            StorageCleanupTask.owner_id == user.id,
            StorageCleanupTask.operation == "delete_object",
            StorageCleanupTask.status.in_(["pending", "retrying"]),
        )
        .order_by(StorageCleanupTask.created_at.asc())
        .limit(20)
    ).all()

    completed = 0
    failed = 0
    for task in tasks:
        # Defense in depth: never use the caller's Storage token to operate on
        # a key outside that caller's own namespace, even if a task row is bad.
        if not _cleanup_key_belongs_to_owner(task.storage_key, user.id):
            task.status = "failed"
            task.last_error_code = "storage_key_owner_mismatch"
            db.commit()
            failed += 1
            continue

        task.status = "retrying"
        task.attempts += 1
        try:
            db.commit()
            _delete_storage_object(task.storage_key, user.access_token)
            task.status = "completed"
            task.last_error_code = None
            db.commit()
            completed += 1
        except Exception:
            db.rollback()
            failed += 1
            # Keep task pending so a later authenticated retry can resume it.
            current = db.scalar(
                select(StorageCleanupTask).where(
                    StorageCleanupTask.id == task.id,
                    StorageCleanupTask.owner_id == user.id,
                )
            )
            if current is not None:
                current.status = "pending"
                current.last_error_code = "storage_cleanup_retry_failed"
                db.commit()

    return {
        "processed": len(tasks),
        "completed": completed,
        "pending": failed,
    }
