# DocuMind AI — Phase 10 status

## Delivered
- Case-law judgment data model and Alembic migration `0005_case_law_research`.
- Manual judgment submission with court level, case title, neutral/reported citation, case number, decision date, bench, judges, tags, headnote, full text, source URL and source reference.
- SHA-256 digest for stored judgment text.
- Admin-only pending queue and independent review. Submitter cannot approve own submission.
- Public search limited to verified judgments, with court, court-level and decision-date filters.
- New Next.js route `/case-law`.
- API registered as version 0.6.0 / phase 10.

## Official discovery sources
- Supreme Court Reports portal: https://scr.sci.gov.in/scrsearch/
- Supreme Court of India: https://www.sci.gov.in/
- e-Committee Judgments and Orders portal: https://judgments.ecourts.gov.in/pdfsearch/
- eCourts services gateway: https://ecourts.gov.in/ecourts2.0/

## Explicit limitations
- No judgments are preloaded, scraped, imported, or marked verified.
- No official bulk API or reuse licence is assumed. The implementation is manual-ingestion only.
- Search is lexical SQL text matching, not semantic case-law retrieval.
- No precedent graph, treatment analysis, cited/citing case extraction, appeal tracking, or automatic good-law status.
- A SHA-256 digest detects changes in stored text but does not authenticate a judgment.
- Court-level selection and citation strings are metadata supplied by an admin and must be checked against the official source.
- No live database migration, Supabase authorization, frontend build, penetration test, legal audit or production deployment is claimed.

## Setup
Run `alembic upgrade head` from the backend directory, then restart the API. Open `/case-law` in the frontend. An administrator must manually submit and independently review each judgment before it appears in public search.

## Review workflow
1. Find the judgment using an official court source.
2. Confirm the court, case title, citation, decision date and original URL.
3. Copy the full text accurately and record the source reference.
4. Submit it as pending using the authenticated admin endpoint.
5. A different administrator independently compares the record with the original source and approves or rejects it.
6. Recheck later appeal or treatment history before relying on it in research.
