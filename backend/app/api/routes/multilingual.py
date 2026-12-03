from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.core.auth import AuthenticatedUser, require_user
from app.services.multilingual import LANGUAGES, TranslationNotConfigured, TranslationProviderError, translate_text

router=APIRouter(prefix="/api/v1/languages", tags=["multilingual legal intelligence"])

class TranslationRequest(BaseModel):
    text: str = Field(min_length=1, max_length=12000)
    source_language: str = Field(min_length=2, max_length=8)
    target_language: str = Field(min_length=2, max_length=8)
    confirm_external_processing: bool = False

@router.get("")
def list_languages():
    return {"languages":LANGUAGES,"english":{"code":"en","name":"English"},"note":"Actual provider support may vary by language pair and configured model."}

@router.post("/translate")
async def translate(body: TranslationRequest, user: AuthenticatedUser = Depends(require_user)):
    if not body.confirm_external_processing:
        raise HTTPException(400,"Confirm that text may be sent to the configured external translation provider")
    try:
        return await translate_text(body.text, body.source_language, body.target_language)
    except ValueError as exc:
        raise HTTPException(422,str(exc))
    except TranslationNotConfigured as exc:
        raise HTTPException(503,str(exc))
    except TranslationProviderError as exc:
        raise HTTPException(502,str(exc))
