from __future__ import annotations

import hmac

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.observability import metrics
from app.database.session import get_db

router = APIRouter(tags=["system"])
API_PHASE = 29
SERVICE_NAME = "documind-ai-api"


@router.get("/health")
def health_check():
    """Liveness probe: confirms the API process responds without dependencies."""
    return {"status": "ok", "service": SERVICE_NAME, "phase": API_PHASE}


@router.get("/ready")
def readiness_check(db: Session = Depends(get_db)):
    """Readiness probe: verifies that the configured database accepts a simple query."""
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="Service is not ready")
    return {"status": "ready", "service": SERVICE_NAME, "phase": API_PHASE}


@router.get("/internal/metrics", include_in_schema=False)
def metrics_endpoint(authorization: str | None = Header(default=None)):
    """Token-protected process metrics. Configure a long random token in production."""
    token = get_settings().monitoring_metrics_token
    if not token or not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=404, detail="Not found")
    supplied = authorization[7:]
    if not hmac.compare_digest(supplied, token):
        raise HTTPException(status_code=404, detail="Not found")
    return Response(
        content=metrics.prometheus(),
        media_type="text/plain; version=0.0.4",
        headers={"Cache-Control": "no-store"},
    )
