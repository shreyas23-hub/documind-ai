from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from datetime import date

import httpx
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import LegalAct, LegalSection, LegalSectionEmbedding


class EmbeddingNotConfigured(RuntimeError):
    pass


STOP_WORDS = {
    "the", "and", "for", "with", "from", "that", "this", "what", "when", "where",
    "which", "who", "whom", "whose", "how", "are", "was", "were", "has", "have",
    "had", "does", "did", "can", "could", "would", "should", "under", "about",
    "into", "than", "then", "them", "they", "their", "there", "here", "not", "but",
    "any", "all", "its", "his", "her", "you", "your", "our", "may", "might",
}


def tokenize(text: str) -> list[str]:
    return [token.casefold() for token in re.findall(r"[\w]+", text, flags=re.UNICODE)
            if len(token) > 1 and token.casefold() not in STOP_WORDS]


def section_text(section: LegalSection, act: LegalAct) -> str:
    return "\n".join(x for x in [act.short_title, act.official_title,
        f"Section {section.section_number}", section.heading or "",
        section.official_text, section.explanation or ""] if x)


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def embed_texts(texts: list[str]) -> list[list[float]]:
    settings = get_settings()
    if not settings.ai_api_key or not settings.ai_base_url or not settings.embedding_model:
        raise EmbeddingNotConfigured("Set AI_API_KEY, AI_BASE_URL and EMBEDDING_MODEL on the backend")
    response = httpx.post(
        settings.ai_base_url.rstrip("/") + "/embeddings",
        headers={"Authorization": f"Bearer {settings.ai_api_key}", "Content-Type": "application/json"},
        json={"model": settings.embedding_model, "input": texts}, timeout=60.0,
    )
    response.raise_for_status()
    data = response.json().get("data", [])
    data.sort(key=lambda item: item.get("index", 0))
    vectors = [item.get("embedding") for item in data]
    if len(vectors) != len(texts) or any(not isinstance(v, list) or not v for v in vectors):
        raise ValueError("Embedding provider returned an unexpected response")
    dims = len(vectors[0])
    if any(len(v) != dims or any(not isinstance(n, (int, float)) or not math.isfinite(n) for n in v) for v in vectors):
        raise ValueError("Embedding vectors have inconsistent or invalid dimensions")
    return vectors


def cosine(a: list[float], b: list[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    denom = math.sqrt(sum(x*x for x in a)) * math.sqrt(sum(y*y for y in b))
    return sum(x*y for x, y in zip(a, b)) / denom if denom else 0.0


def verified_sections(db: Session, as_of: date | None = None):
    stmt = select(LegalSection, LegalAct).join(
        LegalAct, LegalSection.act_id == LegalAct.id
    ).where(
        LegalAct.jurisdiction == "India",
        LegalAct.verification_status == "verified",
        LegalSection.verification_status == "verified",
    )
    if as_of:
        from datetime import datetime, time, timezone
        day_start = datetime.combine(as_of, time.min, tzinfo=timezone.utc)
        day_end = datetime.combine(as_of, time.max, tzinfo=timezone.utc)
        stmt = stmt.where(
            or_(LegalSection.effective_from.is_(None), LegalSection.effective_from <= day_end),
            or_(LegalAct.effective_from.is_(None), LegalAct.effective_from <= day_end),
            or_(LegalSection.effective_until.is_(None), LegalSection.effective_until >= day_start),
        )
    return db.execute(stmt).all()


def _bm25_scores(query: str, rows: list[tuple[LegalSection, LegalAct]]) -> dict:
    query_terms = list(dict.fromkeys(tokenize(query)))
    if not query_terms or not rows:
        return {}
    documents = []
    for section, act in rows:
        title = f"{act.short_title} {act.official_title} Section {section.section_number} {section.heading or ''}"
        body = f"{section.official_text} {section.explanation or ''}"
        documents.append((tokenize(title), tokenize(body), title + "\n" + body))
    n = len(documents)
    avg_len = sum(len(title) + len(body) for title, body, _ in documents) / max(n, 1)
    doc_freq = {term: sum(1 for title, body, _ in documents if term in set(title + body)) for term in query_terms}
    scores = {}
    for (section, _), (title_tokens, body_tokens, full_text) in zip(rows, documents):
        title_counts, body_counts = Counter(title_tokens), Counter(body_tokens)
        length = len(title_tokens) + len(body_tokens)
        score = 0.0
        for term in query_terms:
            df = doc_freq[term]
            idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
            tf = 2.5 * title_counts[term] + body_counts[term]
            if tf:
                denominator = tf + 1.2 * (1 - 0.75 + 0.75 * length / max(avg_len, 1))
                score += idf * (tf * 2.2 / denominator)
        normalized = score / (score + 1.0) if score > 0 else 0.0
        phrase = " ".join(query_terms)
        phrase_bonus = 0.12 if phrase and phrase in " ".join(tokenize(full_text)) else 0.0
        exact_section = bool(re.search(rf"\b{re.escape(section.section_number.casefold())}\b", query.casefold()))
        if exact_section:
            phrase_bonus += 0.08
        final = min(1.0, normalized + phrase_bonus)
        if final > 0:
            scores[section.id] = final
    return scores


def source_record(section: LegalSection, act: LegalAct, score: float, method: str,
                  components: dict | None = None, matched_terms: list[str] | None = None):
    return {
        "source_id": f"law:{act.id}:{section.id}",
        "source_type": "official_legal_text",
        "act": act.official_title,
        "act_number": act.act_number,
        "section": section.section_number,
        "heading": section.heading,
        "text": section.official_text[:6000],
        "explanation": section.explanation,
        "source_url": section.source_url or act.source_url,
        "source_reference": section.source_reference or act.source_reference,
        "effective_from": section.effective_from.isoformat() if section.effective_from else (act.effective_from.isoformat() if act.effective_from else None),
        "effective_until": section.effective_until.isoformat() if section.effective_until else None,
        "last_verified_at": section.last_verified_at.isoformat() if section.last_verified_at else None,
        "text_sha256": section.text_sha256,
        "score": round(float(score), 6),
        "retrieval_method": method,
        "score_components": components or {},
        "matched_terms": matched_terms or [],
    }


def reciprocal_rank_fusion(rankings: list[list], k: int = 60) -> dict:
    """Fuse ranked lists by stable object ID without mixing incomparable raw scores."""
    fused: dict = {}
    for ranking in rankings:
        for rank, item_id in enumerate(ranking, start=1):
            fused[item_id] = fused.get(item_id, 0.0) + 1.0 / (k + rank)
    return fused


def hybrid_search(db: Session, query: str, limit: int = 10, as_of: date | None = None):
    rows = verified_sections(db, as_of)
    if not rows:
        return [], "no_verified_records"

    lexical_scores = _bm25_scores(query, rows)
    lexical_ranked = sorted(lexical_scores, key=lambda item_id: (-lexical_scores[item_id], str(item_id)))
    semantic_scores: dict = {}
    method = "bm25_lexical"
    settings = get_settings()

    if settings.ai_api_key and settings.ai_base_url and settings.embedding_model:
        try:
            query_vector = embed_texts([query])[0]
            ids = [section.id for section, _ in rows]
            stored = db.scalars(select(LegalSectionEmbedding).where(
                LegalSectionEmbedding.section_id.in_(ids),
                LegalSectionEmbedding.model_name == settings.embedding_model,
                LegalSectionEmbedding.dimensions == len(query_vector),
            )).all()
            semantic_scores = {
                record.section_id: max(0.0, cosine(query_vector, record.embedding))
                for record in stored
            }
            method = "hybrid_rrf" if semantic_scores else "bm25_lexical_embedding_index_missing"
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            method = "bm25_lexical_embedding_fallback"

    semantic_ranked = sorted(semantic_scores, key=lambda item_id: (-semantic_scores[item_id], str(item_id)))
    rankings = [lexical_ranked]
    if semantic_ranked:
        rankings.append(semantic_ranked)
    fused = reciprocal_rank_fusion(rankings)
    section_by_id = {section.id: (section, act) for section, act in rows}
    max_fused = max(fused.values(), default=1.0)
    results = []
    for section_id, raw_fused in fused.items():
        section, act = section_by_id[section_id]
        lex = lexical_scores.get(section_id, 0.0)
        sem = semantic_scores.get(section_id, 0.0)
        # RRF drives ordering; normalized component scores are explanatory only.
        score = raw_fused / max_fused
        components = {"bm25": round(lex, 6), "semantic_cosine": round(sem, 6),
                      "rrf": round(score, 6)}
        query_terms = set(tokenize(query))
        content_terms = set(tokenize(section_text(section, act)))
        matched = sorted(query_terms & content_terms)
        results.append((score, section, act, components, matched))

    results.sort(key=lambda item: (-item[0], item[2].short_title, item[1].section_number))
    return [source_record(section, act, score, method, components, matched)
            for score, section, act, components, matched in results[:limit]], method
