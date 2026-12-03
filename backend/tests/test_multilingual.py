from app.services.multilingual import LANGUAGES, SUPPORTED_CODES, split_text, validate_translation

def test_language_catalog_has_22_scheduled_languages():
    assert len(LANGUAGES) == 22
    assert {"kn", "hi", "ta", "te", "ml", "bn", "mr", "gu"}.issubset(SUPPORTED_CODES)

def test_split_text_preserves_all_content():
    source = "Paragraph one.\n\nParagraph two with more words."
    parts = split_text(source, 15)
    assert "".join(parts).replace(" ", "") == source.replace("\n", "").replace(" ", "")

def test_validate_rejects_same_language():
    try:
        validate_translation("hello", "en", "en")
    except ValueError as exc:
        assert "different" in str(exc)
    else:
        raise AssertionError("Expected same-language validation failure")
