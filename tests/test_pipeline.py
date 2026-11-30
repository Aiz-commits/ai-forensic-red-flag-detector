from datetime import date

from forensic.cases import Case
from forensic.facts import FilingRef
from forensic.pipeline import build_panel, test_year as pick_test_year


def case(ticker="F", role="fraud", pair=1, years=(2014, 2017), disc=date(2017, 11, 1), cik=1):
    return Case(ticker, cik, ticker, 3841, role, pair, years, disc, "https://www.sec.gov/x", "")


FILINGS = {
    2015: FilingRef("a15", date(2016, 3, 1), date(2015, 12, 31)),
    2016: FilingRef("a16", date(2017, 3, 1), date(2016, 12, 31)),
    2017: FilingRef("a17", date(2018, 3, 1), date(2017, 12, 31)),
}


def test_test_year_last_before_disclosure():
    assert pick_test_year(case(), FILINGS) == 2016


def test_test_year_none_when_no_fraud_year_before_disclosure():
    assert pick_test_year(case(years=(2016, 2017), disc=date(2016, 1, 1)), FILINGS) is None


def _fact(end, val, accn, filed, start=None):
    d = {"end": end, "val": val, "accn": accn, "filed": filed, "form": "10-K", "fp": "FY", "fy": 0}
    if start:
        d["start"] = start
    return d


def _companyfacts():
    usd = lambda rows: {"units": {"USD": rows}}
    assets, revenue = [], []
    for y, accn, filed in [(2015, "a15", "2016-03-01"), (2016, "a16", "2017-03-01")]:
        assets += [_fact(f"{y}-12-31", 1000 + y, accn, filed), _fact(f"{y-1}-12-31", 999 + y, accn, filed)]
        revenue += [_fact(f"{y}-12-31", 500, accn, filed, f"{y}-01-01"),
                    _fact(f"{y-1}-12-31", 450, accn, filed, f"{y-1}-01-01")]
    return {"facts": {"us-gaap": {"Assets": usd(assets), "Revenues": usd(revenue)}}}


class FakeClient:
    def __init__(self, missing=()):
        self.missing = set(missing)

    def get_json(self, url):
        cik = int(url.split("CIK")[1][:10])
        if cik in self.missing:
            raise RuntimeError("404")
        return _companyfacts()


def test_build_panel_rows_and_peer_uses_fraud_year():
    cases = [case("F", cik=1), case("P", role="peer", cik=2)]
    panel, excluded = build_panel(cases, FakeClient())
    assert excluded.empty
    test_rows = panel[panel.is_test_year]
    assert sorted(test_rows.ticker) == ["F", "P"]
    assert set(test_rows.fiscal_year) == {2016}
    assert set(panel.fiscal_year) == {2015, 2016}
    assert "m_score" in panel.columns and "dso" in panel.columns


def test_excluded_fraud_excludes_its_peer():
    cases = [case("F", cik=1), case("P", role="peer", cik=2)]
    panel, excluded = build_panel(cases, FakeClient(missing={1}))
    assert panel.empty
    assert sorted(excluded.ticker) == ["F", "P"]
    assert all(excluded.reason.str.len() > 0)
