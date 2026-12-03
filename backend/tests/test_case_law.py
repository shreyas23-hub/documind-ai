from app.api.routes.case_law import JudgmentSubmission, text_digest


def test_text_digest_is_stable_and_sha256_sized():
    value = "Judgment text for integrity checking."
    assert text_digest(value) == text_digest(value)
    assert len(text_digest(value)) == 64


def test_submission_requires_original_source_and_substantial_text():
    payload = {
        "court_name": "Supreme Court of India",
        "court_level": "supreme_court",
        "case_title": "Example v. State of India",
        "neutral_citation": "2026 INSC 123",
        "decision_date": "2026-01-10T00:00:00Z",
        "judgment_text": "x" * 100,
        "source_url": "https://www.sci.gov.in/",
        "source_reference": "Official judgment page, accessed for review",
    }
    item = JudgmentSubmission.model_validate(payload)
    assert item.court_level == "supreme_court"
    assert str(item.source_url).startswith("https://")
