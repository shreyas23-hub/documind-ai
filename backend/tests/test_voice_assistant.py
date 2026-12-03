from app.services.voice_assistant import VOICE_LANGUAGES, validate_voice_request


def test_voice_language_catalog_contains_major_indian_languages():
    assert {"en", "hi", "kn", "ta", "te", "ml", "mr", "bn", "gu"}.issubset(VOICE_LANGUAGES)
    assert VOICE_LANGUAGES["kn"]["recognition"] == "kn-IN"


def test_voice_request_returns_answer_language():
    assert validate_voice_request("ನನಗೆ ಕಾನೂನು ಮಾಹಿತಿ ಬೇಕು", "kn") == "Kannada"


def test_voice_request_rejects_unsupported_language():
    try:
        validate_voice_request("question text", "xx")
    except ValueError as exc:
        assert "supports" in str(exc)
    else:
        raise AssertionError("Expected unsupported language error")


def test_voice_request_rejects_empty_transcript():
    try:
        validate_voice_request("  ", "en")
    except ValueError as exc:
        assert "required" in str(exc)
    else:
        raise AssertionError("Expected empty transcript error")
