from app.services.legal_corpus import section_digest

def test_digest_is_stable():
    assert section_digest("section text") == section_digest("section text")

def test_digest_changes_when_text_changes():
    assert section_digest("section text") != section_digest("amended section text")
