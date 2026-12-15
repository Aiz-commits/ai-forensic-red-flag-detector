import pandas as pd

from app.data import company_choices, load_ai, load_cases, load_evaluation, load_panel, load_summary
from app.hidden_names import hidden_labels, hide_names


def test_company_choices_skip_excluded_ticker():
    # XXX is in cases.csv but was excluded from the panel and the evaluation: picking it would crash the page.
    cases = pd.DataFrame({"ticker": ["AAA", "XXX", "BBB"]})
    panel = pd.DataFrame({"ticker": ["AAA", "AAA", "BBB"], "is_test_year": [False, True, True]})
    ev = pd.DataFrame({"ticker": ["AAA", "BBB"]})
    assert company_choices(cases, panel, ev) == ["AAA", "BBB"]


def test_company_choices_need_evaluation_row():
    cases = pd.DataFrame({"ticker": ["AAA", "BBB"]})
    panel = pd.DataFrame({"ticker": ["AAA", "BBB"], "is_test_year": [True, True]})
    ev = pd.DataFrame({"ticker": ["AAA"]})
    assert company_choices(cases, panel, ev) == ["AAA"]


def test_real_data_all_twenty_companies_choosable():
    assert len(company_choices(load_cases(), load_panel(), load_evaluation())) == 20


def test_summary_has_four_detectors():
    assert set(load_summary()) == {"formulas", "ai", "combined_or", "combined_and"}


def test_panel_has_test_year_rows():
    panel = load_panel()
    assert panel.is_test_year.sum() == 20
    assert {"m_score", "z_score", "neutralised"} <= set(panel.columns)


def test_load_ai_existing_and_missing():
    ai = load_ai("CGI", 2016)
    assert ai is not None and 1 <= ai["text_risk_score"] <= 10
    assert load_ai("NOPE", 1999) is None


def test_hidden_labels_never_show_name_or_ticker():
    labels = hidden_labels(load_cases())
    assert len(set(labels.values())) == 20
    assert labels["PEP"] == "Company 02 (honest peer)"


def test_hide_names_keeps_normal_words():
    assert hide_names("partnerships with Arthrex and Stryker.") == "partnerships with [name hidden] and [name hidden]."
    assert hide_names("The Integration Program") == "The Integration Program"
