from __future__ import annotations

import re
from collections import Counter
from typing import Iterable

STOP_WORDS = {
    "the", "and", "for", "with", "from", "that", "this", "what", "when", "where",
    "which", "who", "under", "into", "about", "between", "after", "before", "were",
    "was", "is", "are", "has", "have", "had", "does", "did", "can", "could", "would",
    "should", "not", "but", "any", "all", "its", "his", "her", "their", "there",
}


def tokenize(text: str) -> list[str]:
    return [t.casefold() for t in re.findall(r"[\w]+", text, flags=re.UNICODE)
            if len(t) > 1 and t.casefold() not in STOP_WORDS]


def judgment_search_score(query: str, *, title: str, headnote: str | None,
                           tags: Iterable[str] | None, judgment_text: str) -> tuple[float, list[str]]:
    """Deterministic lexical relevance score; it is not a legal-authority score."""
    terms = list(dict.fromkeys(tokenize(query)))
    if not terms:
        return 0.0, []
    title_tokens = tokenize(title)
    head_tokens = tokenize(headnote or "")
    body_tokens = tokenize(judgment_text[:120_000])
    tag_tokens = tokenize(" ".join(tags or []))
    counts = Counter(title_tokens) + Counter(head_tokens) + Counter(body_tokens) + Counter(tag_tokens)
    title_counts, head_counts, tag_counts = Counter(title_tokens), Counter(head_tokens), Counter(tag_tokens)
    raw = 0.0
    for term in terms:
        raw += min(title_counts[term], 3) * 3.0
        raw += min(head_counts[term], 4) * 2.0
        raw += min(tag_counts[term], 3) * 2.5
        raw += min(counts[term], 8) * 0.35
    matched = sorted(set(terms) & set(counts))
    coverage = len(matched) / len(terms)
    normalized = (raw / (raw + 12.0)) * coverage if raw else 0.0
    return round(normalized, 6), matched


def extract_paragraphs(text: str, max_paragraphs: int = 80) -> list[dict]:
    """Split text into numbered paragraphs without inventing source paragraph IDs."""
    chunks = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", text)]
    chunks = [p for p in chunks if p]
    return [{"sequence": i + 1, "text": p[:5000]} for i, p in enumerate(chunks[:max_paragraphs])]


_CITATION_PATTERNS = [
    re.compile(r"\b\d{4}\s+INSC\s+\d+\b", re.I),
    re.compile(r"\b\d{4}\s+SCC\s+\d+\b", re.I),
    re.compile(r"\bAIR\s+\d{4}\s+SC\s+\d+\b", re.I),
    re.compile(r"\(\d{4}\)\s+\d+\s+SCC\s+\d+\b", re.I),
]


def extract_citation_mentions(text: str, max_mentions: int = 100) -> list[dict]:
    """Extract citation-shaped strings as leads for manual verification only."""
    found: dict[str, int] = {}
    for pattern in _CITATION_PATTERNS:
        for match in pattern.finditer(text):
            key = match.group(0)
            found.setdefault(key, match.start())
            if len(found) >= max_mentions:
                break
    return [{"citation_text": citation, "character_offset": offset,
             "verification_status": "unverified_mention"}
            for citation, offset in sorted(found.items(), key=lambda item: item[1])]
