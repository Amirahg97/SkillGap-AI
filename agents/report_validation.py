"""Deterministic final-report gate, independent of the model's approval."""
from agents.gap_analyzer import gap_analyzer


def validate_report(state):
    expected = gap_analyzer(state)
    actual = state.get("gap_analysis")
    if expected["gap_error"] or not isinstance(actual, dict):
        return {"valid": False, "reason": "Invalid candidate or requirements."}
    if actual != expected["gap_analysis"]:
        return {"valid": False, "reason": "Report differs from deterministic recomputation."}
    return {"valid": True, "reason": "Deterministic report recomputed successfully."}
