import pytest

from forensic.ai_check import validate_ai_output

TEXT = 'Collections remained "strong" across all regions, and demand was robust in the fourth quarter.'


def gap(quote, pattern="none_yet", severity=5):
    return {"metric_trend": "DSO up", "management_quote": quote, "severity": severity,
            "pattern": pattern, "diligence_step": "check aging"}


def test_quote_normalisation():
    raw = {"gaps": [gap("Collections  remained “strong” across all regions")], "text_risk_score": 6, "summary": "x"}
    clean, log = validate_ai_output(raw, TEXT)
    assert len(clean["gaps"]) == 1 and log == []


def test_fabricated_quote_dropped():
    raw = {"gaps": [gap("collections were weak"), gap("demand was robust")], "text_risk_score": 6, "summary": "x"}
    clean, log = validate_ai_output(raw, TEXT)
    assert [g["management_quote"] for g in clean["gaps"]] == ["demand was robust"]
    assert "collections were weak" in log[0]
    assert clean["dropped"] == ["collections were weak"]


def test_every_quote_dropped_raises():
    # The score rests on the gaps; if none of their quotes is real, the score has no support.
    raw = {"gaps": [gap("collections were weak"), gap("sales fell")], "text_risk_score": 9, "summary": "x"}
    with pytest.raises(ValueError, match="every quote"):
        validate_ai_output(raw, TEXT)


def test_no_gaps_given_is_still_valid():
    clean, _ = validate_ai_output({"gaps": [], "text_risk_score": 2, "summary": ""}, TEXT)
    assert clean["text_risk_score"] == 2


def test_score_clamped():
    assert validate_ai_output({"gaps": [], "text_risk_score": 12, "summary": ""}, TEXT)[0]["text_risk_score"] == 10
    assert validate_ai_output({"gaps": [], "text_risk_score": 0, "summary": ""}, TEXT)[0]["text_risk_score"] == 1


def test_bad_pattern_set_none_yet():
    raw = {"gaps": [gap("demand was robust", pattern="made_up")], "text_risk_score": 4, "summary": ""}
    assert validate_ai_output(raw, TEXT)[0]["gaps"][0]["pattern"] == "none_yet"


def test_missing_score_raises():
    with pytest.raises(ValueError):
        validate_ai_output({"gaps": []}, TEXT)
