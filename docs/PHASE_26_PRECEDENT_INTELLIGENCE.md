# Phase 26: Precedent and Citation Intelligence

## Scope
- Record treatment of one independently verified judgment by another independently verified judgment.
- Controlled treatment values: followed, considered, distinguished, overruled, reversed, stayed and affirmed.
- Require a source quotation, source URL and source reference for every submission.
- Require administrator review by someone other than the submitter before an entry appears in public history.
- Resolve citation-like strings against the locally curated verified judgment collection.
- Display recorded treatment events and explicitly avoid claiming that the platform is a complete citator.

## API
- `POST /api/v1/precedents/submissions` (administrator only): submit treatment evidence for review.
- `GET /api/v1/precedents/pending` (administrator only): list pending entries.
- `POST /api/v1/precedents/{treatment_id}/review` (administrator only): verify or reject. Submitter cannot review their own entry.
- `GET /api/v1/precedents/judgments/{judgment_id}/history`: view verified treatment events for a verified target judgment.
- `GET /api/v1/precedents/citations/resolve?q=...`: match citation or title text against verified local judgment records.

## Database
Migration `0008_precedent_intelligence.py` creates `precedent_treatments`, including source/target judgment foreign keys, evidence, provenance, submission/review metadata, uniqueness and check constraints.

## Interpretation safeguards
- AI does not assign precedent status.
- Citation matching is a database lookup, not proof that a citation is correctly formatted or legally relevant.
- `unknown_no_verified_treatment_records` means no verified entries exist in this database, not that the judgment is good law.
- Conflicting positive and adverse entries are surfaced as requiring legal review.
- This is not a complete citator. Appeal lineage, bench strength, jurisdiction-specific binding force, automatic treatment discovery and authoritative coverage are not implemented.

## Deployment
Run the normal Alembic migration process to apply revision `0008_precedent_intelligence`. No judgment or treatment records are seeded. Administrators must curate evidence from authoritative sources and independently review it.
