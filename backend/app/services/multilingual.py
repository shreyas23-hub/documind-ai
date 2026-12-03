from __future__ import annotations

import re
import httpx
from app.core.config import get_settings

# ISO language codes for the 22 languages in the Eighth Schedule.
LANGUAGES = [
    {"code":"as", "name":"Assamese", "script":"অসমীয়া"},
    {"code":"bn", "name":"Bengali", "script":"বাংলা"},
    {"code":"brx", "name":"Bodo", "script":"बड़ो"},
    {"code":"doi", "name":"Dogri", "script":"डोगरी"},
    {"code":"gu", "name":"Gujarati", "script":"ગુજરાતી"},
    {"code":"hi", "name":"Hindi", "script":"हिन्दी"},
    {"code":"kn", "name":"Kannada", "script":"ಕನ್ನಡ"},
    {"code":"ks", "name":"Kashmiri", "script":"कॉशुर"},
    {"code":"kok", "name":"Konkani", "script":"कोंकणी"},
    {"code":"mai", "name":"Maithili", "script":"मैथिली"},
    {"code":"ml", "name":"Malayalam", "script":"മലയാളം"},
    {"code":"mni", "name":"Manipuri (Meitei)", "script":"মেইতেই"},
    {"code":"mr", "name":"Marathi", "script":"मराठी"},
    {"code":"ne", "name":"Nepali", "script":"नेपाली"},
    {"code":"or", "name":"Odia", "script":"ଓଡ଼ିଆ"},
    {"code":"pa", "name":"Punjabi", "script":"ਪੰਜਾਬੀ"},
    {"code":"sa", "name":"Sanskrit", "script":"संस्कृतम्"},
    {"code":"sat", "name":"Santali", "script":"ᱥᱟᱱᱛᱟᱲᱤ"},
    {"code":"sd", "name":"Sindhi", "script":"سنڌي"},
    {"code":"ta", "name":"Tamil", "script":"தமிழ்"},
    {"code":"te", "name":"Telugu", "script":"తెలుగు"},
    {"code":"ur", "name":"Urdu", "script":"اردو"},
]
SUPPORTED_CODES = {x["code"] for x in LANGUAGES} | {"en"}

class TranslationNotConfigured(Exception): pass
class TranslationProviderError(Exception): pass


def validate_translation(text: str, source_language: str, target_language: str) -> None:
    settings = get_settings()
    if not text or not text.strip():
        raise ValueError("Text is required")
    if len(text) > settings.translation_max_characters:
        raise ValueError(f"Text exceeds the {settings.translation_max_characters}-character limit")
    if source_language not in SUPPORTED_CODES or target_language not in SUPPORTED_CODES:
        raise ValueError("Unsupported language code. Check the supported language list.")
    if source_language == target_language:
        raise ValueError("Source and target languages must be different")


def split_text(text: str, limit: int) -> list[str]:
    # Split at paragraph/sentence/space boundaries without dropping characters.
    parts=[]; remaining=text.strip()
    while remaining:
        if len(remaining) <= limit:
            parts.append(remaining); break
        cut=max(remaining.rfind("\n", 0, limit+1), remaining.rfind(". ", 0, limit+1), remaining.rfind(" ", 0, limit+1))
        if cut < max(100, limit//3): cut=limit
        else: cut += 1
        parts.append(remaining[:cut].strip())
        remaining=remaining[cut:].strip()
    return parts


async def _translate_chunk(client: httpx.AsyncClient, text: str, source: str, target: str) -> str:
    settings=get_settings()
    payload={
        "pipelineTasks":[{"taskType":"translation","config":{"language":{"sourceLanguage":source,"targetLanguage":target},"serviceId":settings.bhashini_translation_service_id}}],
        "inputData":{"input":[{"source":text}]}
    }
    try:
        response=await client.post(settings.bhashini_api_url, headers={"Authorization":settings.bhashini_inference_api_key or "", "Content-Type":"application/json"}, json=payload)
        response.raise_for_status()
        data=response.json()
        translated=data["pipelineResponse"][0]["output"][0]["target"]
        if not isinstance(translated,str) or not translated.strip(): raise ValueError("Empty translation")
        return translated
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise TranslationProviderError("Translation provider failed or returned an unexpected response") from exc


async def translate_text(text: str, source_language: str, target_language: str) -> dict:
    validate_translation(text, source_language, target_language)
    settings=get_settings()
    if not settings.bhashini_inference_api_key:
        raise TranslationNotConfigured("BHASHINI is not configured. Add BHASHINI_INFERENCE_API_KEY to the backend environment.")
    chunks=split_text(text, settings.translation_chunk_characters)
    results=[]
    timeout=httpx.Timeout(45.0, connect=10.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        for chunk in chunks:
            results.append(await _translate_chunk(client, chunk, source_language, target_language))
    return {"source_language":source_language,"target_language":target_language,"translated_text":"\n\n".join(results),"chunks_translated":len(results),"provider":"BHASHINI","stored":False,"source_text_preserved":True}
