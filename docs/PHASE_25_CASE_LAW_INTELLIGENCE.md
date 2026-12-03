# Phase 25: Case Law Intelligence and Judgment Search

## Delivered

- Relevance-ranked search over independently verified judgments, with court and date filters.
- Weighted lexical ranking across case title, headnote, subject tags and judgment text.
- Judgment text paragraph splitting with generated sequence numbers.
- Extraction of common Indian citation-shaped strings as explicitly unverified mentions.
- Similar-judgment recommendations based on text overlap.
- All new detail endpoints restrict access to judgments with `verification_status = verified`.

## API

- `GET /api/v1/case-law/intelligence/search?q=...&court=...&court_level=...&from_date=...&to_date=...&limit=...`
- `GET /api/v1/case-law/{judgment_id}/paragraphs`
- `GET /api/v1/case-law/{judgment_id}/citation-mentions`
- `GET /api/v1/case-law/{judgment_id}/similar?limit=5`

## Important limits

This phase is a lexical research aid, not a full semantic judgment engine. It does not use vector embeddings, a vector index, legal citation graph, court hierarchy analysis, or authoritative precedent-treatment data. Similarity scores do not indicate that one case is binding, followed, distinguished, overruled, stayed or reversed. Citation-shaped strings are not verified citations. Generated paragraph sequence numbers are not official paragraph numbers. Users must inspect the original official judgment and subsequent history before relying on it.

The search currently loads at most 500 verified judgments before ranking. This is a bounded prototype, not suitable for a large corpus without database-side full-text/vector indexing and pagination.

## Security and legal safeguards

Only verified judgment records are returned. The system does not expose pending/rejected records through these endpoints. It does not infer legal outcomes or claim a judgment remains good law. Do not ingest confidential case files or publish a judgment without checking its source and reuse permissions.

## Validation

Run `pytest backend/tests/test_judgment_intelligence.py` from the backend environment. Full database, frontend, live corpus and production deployment tests must be performed separately.
