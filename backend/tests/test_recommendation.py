from gridguard_ai.recommendations import recommendation_for


def test_missing_history_is_not_low_risk_evidence():
    action, rationale = recommendation_for([], {"has_history": False}, "Low")
    assert "Verify" in action
    assert "not evidence of low risk" in rationale


def test_breakdown_drives_check():
    action, _ = recommendation_for(["Prior breakdown notifications: 2"], {"has_history": True}, "High")
    assert "breakdown" in action
