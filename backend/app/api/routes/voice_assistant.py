from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import AuthenticatedUser, require_user
from app.database.session import get_db
from app.services.legal_assistant import retrieve_legal_sources, build_grounded_answer
from app.services.voice_assistant import VOICE_LANGUAGES, validate_voice_request

router = APIRouter(prefix="/api/v1/voice-assistant", tags=["voice legal assistant"])


class VoiceQuestionRequest(BaseModel):
    transcript: str = Field(min_length=1, max_length=3000)
    language_code: str = Field(min_length=2, max_length=5)
    incident_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


@router.get("/languages")
def voice_languages():
    return {"languages": [{"code": code, **details} for code, details in VOICE_LANGUAGES.items()],
            "speech_recognition": "Browser-dependent Web Speech API",
            "note": "Speech recognition availability and processing location depend on the browser and device."}


@router.post("/ask")
def ask_by_voice(
    body: VoiceQuestionRequest,
    user: AuthenticatedUser = Depends(require_user),
    db: Session = Depends(get_db),
):
    try:
        answer_language = validate_voice_request(body.transcript, body.language_code)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    sources = retrieve_legal_sources(db, body.transcript)
    result = build_grounded_answer(body.transcript, sources, answer_language, body.incident_date)
    return {
        **result,
        "transcript": body.transcript,
        "language_code": body.language_code,
        "jurisdiction": "India",
        "source_count": len(sources),
        "voice_audio_uploaded": False,
        "disclaimer": result.get("disclaimer") or "General legal information only, not legal advice. Consult a qualified advocate.",
    }
