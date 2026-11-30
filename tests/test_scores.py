from dataclasses import replace

from pytest import approx

from forensic.facts import Statement
from forensic.scores import altman_z, beneish, trend_metrics

PREV = Statement(revenue=1000, cogs=600, receivables=100, current_assets=400, ppe_net=300,
                 securities=0, total_assets=1000, depreciation=50, sga=100,
                 current_liabilities=200, long_term_debt=200, net_income=80, cfo=100)
CUR = Statement(revenue=1200, cogs=750, receivables=180, current_assets=500, ppe_net=320,
                securities=0, total_assets=1200, depreciation=50, sga=110,
                current_liabilities=250, long_term_debt=250, net_income=120, cfo=60,
                retained_earnings=300, ebit=180, market_value_equity=900, total_liabilities=600)


def test_beneish_components():
    r = beneish(CUR, PREV)
    expected = {"DSRI": 1.5, "GMI": 1.066667, "AQI": 1.055556, "SGI": 1.2, "DEPI": 1.057143,
                "SGAI": 0.916667, "LVGI": 1.041667, "TATA": 0.05}
    for key, val in expected.items():
        assert r[key] == approx(val, rel=1e-4), key


def test_m_score():
    r = beneish(CUR, PREV)
    assert r["m_score"] == approx(-1.5427, abs=1e-3)
    assert r["m_flag"] is True


def test_altman():
    r = altman_z(CUR)
    assert r["z_score"] == approx(2.995, abs=1e-3)
    assert r["z_distress"] is False


def test_missing_sga_gives_none():
    r = beneish(replace(CUR, sga=None), PREV)
    assert r["SGAI"] is None
    assert r["m_score"] is None
    assert r["m_flag"] is None


def test_line_not_reported_in_either_year_is_neutral():
    r = beneish(replace(CUR, cogs=None, sga=None), replace(PREV, cogs=None, sga=None))
    assert r["GMI"] == 1.0 and r["SGAI"] == 1.0
    assert r["neutralised"] == "GMI,SGAI"
    assert r["m_score"] is not None


def test_core_component_missing_is_never_neutralised():
    r = beneish(replace(CUR, receivables=None), replace(PREV, receivables=None))
    assert r["DSRI"] is None and r["m_score"] is None


def test_neutralised_empty_when_all_reported():
    assert beneish(CUR, PREV)["neutralised"] == ""


def test_zero_division_gives_none():
    r = beneish(CUR, replace(PREV, revenue=0))
    assert r["m_score"] is None


def test_altman_missing_market_value():
    r = altman_z(replace(CUR, market_value_equity=None))
    assert r["z_score"] is None and r["z_distress"] is None


def test_trend_metrics():
    t = trend_metrics(CUR, PREV)
    assert t["revenue_growth"] == approx(0.2)
    assert t["dso"] == approx(180 / 1200 * 365)
    assert t["cash_conversion"] == approx(0.5)
    assert t["accruals_ratio"] == approx(0.05)
