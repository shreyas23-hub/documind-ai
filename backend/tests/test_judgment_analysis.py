from app.services.judgment_analysis import validate_analysis_payload

def test_evidence_quote_requires_exact_match():
    source = "The appeal is allowed. The conviction is set aside."
    payload = {
        "case_overview": "Appeal judgment",
        "material_facts": [{"statement": "The appeal succeeded", "evidence_quote": "The appeal is allowed."}],
        "legal_issues": [{"statement": "A question was considered", "evidence_quote": "The appeal was allowed."}],
        "holding": "Conviction set aside",
        "disposition": "Appeal allowed",
    }
    result = validate_analysis_payload(payload, source, "judgment-1")
    assert result["material_facts"][0]["evidence_verified"] is True
    assert result["legal_issues"][0]["evidence_verified"] is False
    assert result["material_facts"][0]["source_judgment_id"] == "judgment-1"

def test_missing_sections_are_returned_as_empty():
    result = validate_analysis_payload({}, "judgment text", "j-2")
    assert result["cited_cases"] == []
    assert result["holding"] == ""
