from app.services.precedent_intelligence import summarize_treatment_status


def test_no_records_means_unknown_not_good_law():
    assert summarize_treatment_status([]) == "unknown_no_verified_treatment_records"


def test_adverse_treatment_is_reported_as_recorded_not_final_validity():
    assert summarize_treatment_status(["overruled"]) == "verified_adverse_treatment_recorded"


def test_positive_and_adverse_records_are_flagged_as_conflicting():
    assert summarize_treatment_status(["followed", "reversed"]) == "conflicting_verified_treatment_requires_legal_review"


def test_neutral_treatment_does_not_infer_current_status():
    assert summarize_treatment_status(["considered", "distinguished"]) == "verified_treatment_history_available_no_current_status_inferred"
