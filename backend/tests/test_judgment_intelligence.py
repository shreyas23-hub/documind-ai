from app.services.judgment_intelligence import (
    extract_citation_mentions,
    extract_paragraphs,
    judgment_search_score,
    tokenize,
)


def test_tokenize_removes_common_stop_words():
    assert tokenize("What is the law under this Act?") == ["law", "act"]


def test_judgment_search_prioritizes_title_and_headnote_matches():
    score, matched = judgment_search_score(
        "constitutional privacy", title="Right to Privacy", headnote="Constitutional law",
        tags=["fundamental rights"], judgment_text="A reasoned judgment about privacy.",
    )
    assert score > 0
    assert set(matched) == {"constitutional", "privacy"}


def test_unrelated_query_has_zero_score():
    score, matched = judgment_search_score(
        "marine biology", title="Right to Privacy", headnote="Constitutional law",
        tags=["fundamental rights"], judgment_text="A reasoned judgment about privacy.",
    )
    assert score == 0
    assert matched == []


def test_paragraph_extraction_uses_generated_sequence_numbers():
    result = extract_paragraphs("First paragraph.\n\nSecond paragraph.")
    assert result == [
        {"sequence": 1, "text": "First paragraph."},
        {"sequence": 2, "text": "Second paragraph."},
    ]


def test_citation_mentions_are_explicitly_unverified():
    result = extract_citation_mentions("See 2024 INSC 123 and (2022) 5 SCC 1.")
    assert len(result) == 2
    assert all(item["verification_status"] == "unverified_mention" for item in result)
