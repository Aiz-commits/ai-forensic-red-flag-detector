import pandas as pd

from app.data import company_choices, filing_url, load_ai, load_cases, load_evaluation, load_panel, load_summary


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


def test_filing_url():
    assert filing_url(1, "0000001-17-000001") == "https://www.sec.gov/Archives/edgar/data/1/000000117000001/"
