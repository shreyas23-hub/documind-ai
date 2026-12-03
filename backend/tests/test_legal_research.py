from types import SimpleNamespace
from app.services.legal_research import cosine, digest, section_text

def test_cosine_similarity_identical_vectors():
    assert abs(cosine([1.0, 0.0], [1.0, 0.0]) - 1.0) < 1e-9

def test_cosine_similarity_orthogonal_vectors():
    assert abs(cosine([1.0, 0.0], [0.0, 1.0])) < 1e-9

def test_cosine_invalid_dimensions_returns_zero():
    assert cosine([1.0], [1.0, 2.0]) == 0.0

def test_digest_changes_when_source_text_changes():
    assert digest("original") != digest("amended")

def test_section_text_includes_act_and_section_context():
    section = SimpleNamespace(section_number="12", heading="Example", official_text="Official wording", explanation=None)
    act = SimpleNamespace(short_title="Test Act", official_title="The Test Act, 2026")
    result = section_text(section, act)
    assert "Test Act" in result and "Section 12" in result and "Official wording" in result

from app.services.legal_research import tokenize, reciprocal_rank_fusion, _bm25_scores


def test_tokenize_removes_common_stop_words_and_normalizes_case():
    assert tokenize("What are RIGHTS under the Constitution?") == ["rights", "constitution"]


def test_reciprocal_rank_fusion_rewards_consensus_between_rankings():
    fused = reciprocal_rank_fusion([["a", "b"], ["b", "a"]])
    assert fused["a"] == fused["b"]
    consensus = reciprocal_rank_fusion([["a", "b"], ["a", "c"]])
    assert consensus["a"] > consensus["b"]


def test_bm25_prefers_document_with_relevant_heading_and_text():
    section_a = SimpleNamespace(id="a", section_number="21", heading="Protection against arrest", official_text="A person has protection against unlawful arrest", explanation=None)
    act_a = SimpleNamespace(short_title="Constitution", official_title="Constitution of India")
    section_b = SimpleNamespace(id="b", section_number="8", heading="Definitions", official_text="General definitions and interpretation", explanation=None)
    act_b = SimpleNamespace(short_title="Other Act", official_title="Other Act")
    scores = _bm25_scores("protection against unlawful arrest", [(section_a, act_a), (section_b, act_b)])
    assert scores["a"] > scores.get("b", 0)
