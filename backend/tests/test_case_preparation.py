from app.services.case_preparation import validate_case_preparation


def test_quotes_are_verified_against_extracted_pages():
    pages = [{"page": 2, "text": "The agreement shall terminate on 30 June 2027."}]
    data = {
        "document_type": "Agreement",
        "key_facts": [
            {"statement": "Termination date is specified.", "evidence_quote": "terminate on 30 June 2027"},
            {"statement": "A penalty is specified.", "evidence_quote": "Penalty of Rs. 10,000"},
        ],
    }
    result = validate_case_preparation(data, pages, "doc-1")
    assert result["key_facts"][0]["evidence_verified"] is True
    assert result["key_facts"][0]["page"] == 2
    assert result["key_facts"][1]["evidence_verified"] is False
    assert result["source_coverage"]["truncated"] is False


def test_missing_categories_default_to_empty_and_truncation_is_reported():
    pages = [{"page": 1, "text": "x" * 80001}]
    result = validate_case_preparation({}, pages, "doc-2")
    assert result["timeline"] == []
    assert result["source_coverage"]["truncated"] is True
    assert "not legal advice" in result["disclaimer"].lower()
