from app.services.document_intelligence import analyze_text, answer_from_document


def test_analysis_extracts_dates_and_legal_references():
    text = "The notice was issued on 12/08/2026. The matter refers to Section 420 and Article 21."
    result = analyze_text(text, [{"page": 1, "text": text}])
    assert "12/08/2026" in result["dates"]
    assert any("420" in ref for ref in result["legal_references"])
    assert any("21" in ref for ref in result["legal_references"])


def test_question_returns_matching_passage_and_location():
    pages = [{"page": 3, "text": "The agreement shall terminate on written notice of thirty days."}]
    result = answer_from_document("What is the notice period in the agreement?", pages)
    assert result["evidence"]
    assert result["evidence"][0]["page"] == 3


def test_unmatched_question_returns_no_evidence():
    result = answer_from_document("What is the weather forecast?", [{"page": 1, "text": "This is a legal agreement."}])
    assert result["evidence"] == []


def test_extraction_payload_is_encrypted_and_round_trips():
    from cryptography.fernet import Fernet
    from app.services.document_intelligence import encrypt_extraction, decrypt_extraction
    key = Fernet.generate_key().decode()
    pages = [{"page": 2, "text": "Private client text"}]
    encrypted = encrypt_extraction("Private client text", pages, key)
    assert "Private client text" not in encrypted
    assert decrypt_extraction(encrypted, key) == ("Private client text", pages)
