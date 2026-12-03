from collections.abc import Iterable

ADVERSE_TREATMENTS = {"overruled", "reversed", "stayed"}
POSITIVE_TREATMENTS = {"followed", "affirmed"}
ALLOWED_TREATMENTS = ADVERSE_TREATMENTS | POSITIVE_TREATMENTS | {"considered", "distinguished"}


def summarize_treatment_status(treatments: Iterable[str]) -> str:
    """Summarize recorded verified labels without claiming a complete legal status."""
    values = set(treatments)
    if not values:
        return "unknown_no_verified_treatment_records"
    has_adverse = bool(values & ADVERSE_TREATMENTS)
    has_positive = bool(values & POSITIVE_TREATMENTS)
    if has_adverse and has_positive:
        return "conflicting_verified_treatment_requires_legal_review"
    if has_adverse:
        return "verified_adverse_treatment_recorded"
    if has_positive:
        return "verified_positive_treatment_recorded"
    return "verified_treatment_history_available_no_current_status_inferred"
