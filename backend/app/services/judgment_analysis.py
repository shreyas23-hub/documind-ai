from __future__ import annotations
import json
import re
from typing import Any
import httpx
from app.core.config import get_settings

class AnalysisNotConfigured(RuntimeError):
    pass

class AnalysisProviderError(RuntimeError):
    pass

ANALYSIS_KEYS = {
    "case_overview", "material_facts", "legal_issues", "petitioner_arguments",
    "respondent_arguments", "court_reasoning", "holding", "disposition",
    "cited_cases", "statutory_references", "limitations"
}

def _clean_text(value: Any, max_length: int = 12000) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip()[:max_length]

def validate_analysis_payload(data: Any, judgment_text: str, judgment_id: str) -> dict:
    """Validate shape and require every model-supplied evidence quote to match verbatim."""
    if not isinstance(data, dict):
        raise ValueError("Analysis response must be a JSON object")
    result = {}
    for key in ANALYSIS_KEYS:
        value = data.get(key, [])
        if key in {"case_overview", "holding", "disposition"}:
            result[key] = _clean_text(value)
        else:
            if not isinstance(value, list):
                raise ValueError(f"{key} must be a list")
            checked = []
            for item in value[:20]:
                if isinstance(item, str):
                    checked.append({"statement": _clean_text(item, 3000), "evidence_quote": None, "source_judgment_id": judgment_id, "evidence_verified": False})
                    continue
                if not isinstance(item, dict):
                    continue
                statement = _clean_text(item.get("statement"), 3000)
                quote = _clean_text(item.get("evidence_quote"), 1200)
                verified = bool(quote) and quote in judgment_text
                checked.append({"statement": statement, "evidence_quote": quote or None, "source_judgment_id": judgment_id, "evidence_verified": verified})
            result[key] = checked
    return result

def analyze_judgment(judgment: Any) -> dict:
    settings = get_settings()
    if not settings.ai_api_key or not settings.ai_base_url or not settings.ai_model:
        raise AnalysisNotConfigured("Configure AI_API_KEY, AI_BASE_URL and AI_MODEL on the backend")
    source = judgment.judgment_text
    # Bound payload size. This is a single-pass analysis, not a claim of exhaustive coverage.
    source_for_model = source[:100000]
    prompt = f'''You are a cautious legal-document analysis assistant. Analyze this Indian court judgment only.
Return ONLY valid JSON with keys: case_overview (string), material_facts (array), legal_issues (array), petitioner_arguments (array), respondent_arguments (array), court_reasoning (array), holding (string), disposition (string), cited_cases (array), statutory_references (array), limitations (array).
Each array item must be an object: {{"statement":"concise description","evidence_quote":"an exact verbatim quote from the supplied judgment, or empty string"}}.
Rules: Do not invent facts, arguments, holdings, citations, sections, procedural history, or outcome. Separate party submissions from court findings. If the judgment does not state something, omit it or say not stated. Do not infer a legal rule beyond the text. Do not claim that the judgment remains good law. Mark ambiguity in limitations. Keep quotes short and exact. This is analysis, not legal advice.
CASE TITLE: {judgment.case_title}
COURT: {judgment.court_name}
DECISION DATE: {judgment.decision_date.isoformat()}
CITATION: {judgment.neutral_citation or judgment.reported_citation or 'Not recorded'}
JUDGMENT TEXT (may be truncated at 100,000 characters):
{source_for_model}'''
    try:
        response = httpx.post(
            settings.ai_base_url.rstrip("/") + "/chat/completions",
            headers={"Authorization": f"Bearer {settings.ai_api_key}", "Content-Type": "application/json"},
            json={"model": settings.ai_model, "temperature": 0, "messages":[{"role":"system","content":"Return only valid JSON. Follow the supplied schema exactly."},{"role":"user","content":prompt}]},
            timeout=120.0,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        if not isinstance(content, str):
            raise ValueError("Provider returned non-text content")
        content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip(), flags=re.I)
        parsed = json.loads(content)
        return validate_analysis_payload(parsed, source, str(judgment.id))
    except (httpx.HTTPError, KeyError, IndexError, TypeError, json.JSONDecodeError, ValueError) as exc:
        raise AnalysisProviderError("The AI provider response could not be safely validated") from exc
