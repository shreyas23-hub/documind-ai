from app.services.legal_assistant import build_grounded_answer

def test_no_sources_does_not_guess():
    result = build_grounded_answer("What offence applies?", [])
    assert result["grounding"] == "no_relevant_sources"
    assert "will not guess" in result["answer"]

def test_sources_without_ai_key_return_retrieval_only(monkeypatch):
    from app.core.config import get_settings
    settings = get_settings()
    monkeypatch.setattr(settings, "ai_api_key", None)
    monkeypatch.setattr(settings, "ai_base_url", None)
    monkeypatch.setattr(settings, "ai_model", None)
    source = {
        "source_id": "law:act:section", "source_type": "official_legal_text",
        "act": "Example Act", "section": "1", "text": "Example official text",
        "source_url": "https://www.indiacode.nic.in/"
    }
    result = build_grounded_answer("question", [source])
    assert result["grounding"] == "retrieval_only"
    assert result["citations"][0]["source_id"] == "law:act:section"


def test_gemini_response_extracts_text():
    from app.services.legal_assistant import _extract_gemini_text
    assert _extract_gemini_text({"candidates": [{"content": {"parts": [{"text": "Grounded [law:a:b]"}]}}]}) == "Grounded [law:a:b]"


def test_ai_answer_without_valid_citation_is_withheld(monkeypatch):
    from app.core.config import get_settings
    import app.services.legal_assistant as service
    settings = get_settings()
    monkeypatch.setattr(settings, "ai_api_key", "test-key")
    monkeypatch.setattr(settings, "ai_model", "gemini-test")
    monkeypatch.setattr(settings, "ai_provider", "gemini")
    monkeypatch.setattr(service, "_call_gemini", lambda *args: "This is a legal conclusion without citations.")
    source = {"source_id": "law:act:section", "source_type": "official_legal_text", "act": "Example Act", "section": "1", "text": "Official text"}
    result = service.build_grounded_answer("Explain this", [source])
    assert result["grounding"] == "citation_validation_fallback"
    assert "withheld" in result["answer"]


def test_ai_answer_removes_fabricated_source_ids(monkeypatch):
    from app.core.config import get_settings
    import app.services.legal_assistant as service
    settings = get_settings()
    monkeypatch.setattr(settings, "ai_api_key", "test-key")
    monkeypatch.setattr(settings, "ai_model", "gemini-test")
    monkeypatch.setattr(settings, "ai_provider", "gemini")
    monkeypatch.setattr(service, "_call_gemini", lambda *args: "The supplied text says this [law:act:section]. Fake claim [law:fake:fake].")
    source = {"source_id": "law:act:section", "source_type": "official_legal_text", "act": "Example Act", "section": "1", "text": "Official text"}
    result = service.build_grounded_answer("Explain this", [source])
    assert "[law:fake:fake]" not in result["answer"]
    assert result["citations"][0]["source_id"] == "law:act:section"


def test_gemini_request_uses_backend_key_and_configured_model(monkeypatch):
    import app.services.legal_assistant as service
    from app.core.config import get_settings
    settings = get_settings()
    monkeypatch.setattr(settings, "ai_api_key", "secret-test-key")
    monkeypatch.setattr(settings, "ai_model", "gemini-test-model")
    captured = {}
    class FakeResponse:
        def raise_for_status(self):
            return None
        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": "Grounded answer [law:a:b]"}]}}]}
    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return FakeResponse()
    monkeypatch.setattr(service.httpx, "post", fake_post)
    result = service._call_gemini(settings, "system instructions", {"question": "test"})
    assert result == "Grounded answer [law:a:b]"
    assert "gemini-test-model:generateContent" in captured["url"]
    assert captured["headers"]["x-goog-api-key"] == "secret-test-key"


def test_ask_request_rejects_invalid_incident_date():
    import pytest
    from pydantic import ValidationError
    from app.api.routes.legal_assistant import AskRequest
    with pytest.raises(ValidationError):
        AskRequest(question="Explain this issue", incident_date="not-a-date")
