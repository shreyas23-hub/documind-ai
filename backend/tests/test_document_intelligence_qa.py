import pytest
from cryptography.fernet import Fernet
from app.services.document_intelligence import (
    analyze_text,
    answer_from_document,
    encrypt_extraction,
    decrypt_extraction,
)


def test_analysis_extracts_dates_and_legal_references_without_claiming_verification():
    text = "The agreement was signed on 12/09/2026. Article 21 applies to this example. " \
           "The parties must review the notice before taking any further action."
    result = analyze_text(text, [{"page": 1, "text": text}])
    assert "12/09/2026" in result["dates"]
    assert any("21" in ref for ref in result["legal_references"])
    assert "unverified" in result["note"].lower()


def test_document_question_matching_returns_page_evidence():
    pages = [
        {"page": 2, "text": "The payment deadline is 30 days after receipt of the notice."},
        {"page": 4, "text": "The agreement describes the governing law and jurisdiction."},
    ]
    result = answer_from_document("What is the payment deadline?", pages)
    assert result["method"] == "keyword_match"
    assert result["evidence"]
    assert result["evidence"][0]["page"] == 2
    assert "not a document search" not in result["answer"].lower()
    assert "not an AI legal conclusion" in result["answer"]


def test_document_question_matching_returns_empty_when_no_terms_match():
    result = answer_from_document("Who is the astronaut?", [{"page": 1, "text": "This contract concerns rent and payment."}])
    assert result["evidence"] == []
    assert "could not find" in result["answer"].lower()


def test_encrypted_extraction_round_trip_and_wrong_key_rejected():
    key = Fernet.generate_key().decode("ascii")
    pages = [{"page": 1, "text": "Confidential sample text"}]
    token = encrypt_extraction("Confidential sample text", pages, key)
    assert decrypt_extraction(token, key) == ("Confidential sample text", pages)
    other_key = Fernet.generate_key().decode("ascii")
    with pytest.raises(RuntimeError):
        decrypt_extraction(token, other_key)


def test_encryption_requires_configured_key():
    with pytest.raises(RuntimeError):
        encrypt_extraction("text", [], None)
