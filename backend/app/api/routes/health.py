from __future__ import annotations
import hmac
from fastapi import APIRouter, Depends, Header, HTTPException, Response
from sqlalchemy import text
from app.core.config import get_settings
from app.core.observability import metrics
from app.database.session import get_db
from sqlalchemy.orm import Session

router = APIRouter(tags=["system"])


@router.get("/health")
def health_check():
    """Liveness probe: confirms the API process responds, without dependencies."""
    return {"status": "ok", "service": "documind-ai-api", "phase": 21}


@router.get("/ready")
def readiness_check(db: Session = Depends(get_db)):
    """Readiness probe: verifies that the configured database accepts a simple query."""
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="Service is not ready")
    return {"status": "ready", "service": "documind-ai-api", "phase": 21}


@router.get("/internal/metrics", include_in_schema=False)
def metrics_endpoint(response: Response, authorization: str | None = Header(default=None)):
    """Token-protected process metrics. Configure a long random token in production."""
    token = get_settings().monitoring_metrics_token
    if not token or not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=404, detail="Not found")
    supplied = authorization[7:]
    if not hmac.compare_digest(supplied, token):
        raise HTTPException(status_code=404, detail="Not found")
    response.headers["Cache-Control"] = "no-store"
    return Response(content=metrics.prometheus(), media_type="text/plain; version=0.0.4", headers={"Cache-Control": "no-store"})
