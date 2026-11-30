from datetime import date

from forensic.facts import extract_pair, list_original_10ks


def f(end, val, accn, filed, start=None, form="10-K"):
    d = {"end": end, "val": val, "accn": accn, "filed": filed, "form": form, "fp": "FY", "fy": 0}
    if start:
        d["start"] = start
    return d


def cf_from(tags: dict, dei: dict | None = None) -> dict:
    facts = {"us-gaap": {t: {"units": {"USD": v}} for t, v in tags.items()}}
    if dei:
        facts["dei"] = {t: {"units": {"USD": v}} for t, v in dei.items()}
    return {"facts": facts}


A, B = "A-2016", "B-2017"


def two_filings_cf(revenue_tag="Revenues"):
    return cf_from({
        "Assets": [
            f("2016-12-31", 5000, A, "2017-02-20"),
            f("2015-12-31", 4000, A, "2017-02-20"),
            f("2017-12-31", 6000, B, "2018-02-20"),
            f("2016-12-31", 4900, B, "2018-02-20"),
        ],
        revenue_tag: [
            f("2016-12-31", 1000, A, "2017-02-20", start="2016-01-01"),
            f("2015-12-31", 800, A, "2017-02-20", start="2015-01-01"),
            f("2017-12-31", 1100, B, "2018-02-20", start="2017-01-01"),
            f("2016-12-31", 900, B, "2018-02-20", start="2016-01-01"),
        ],
    })


def test_uses_first_filing_not_restatement():
    cf = two_filings_cf()
    filings = list_original_10ks(cf)
    assert filings[2016].accession == A
    cur, _ = extract_pair(cf, filings[2016])
    assert cur.revenue == 1000
    assert cur.total_assets == 5000


def test_june_fiscal_year():
    cf = cf_from({"Assets": [f("2017-06-30", 10, "C", "2017-08-28")]})
    assert list_original_10ks(cf)[2017].period_end == date(2017, 6, 30)


def test_52_53_week_year_ending_early_january():
    cf = cf_from({"Assets": [
        f("2016-01-03", 10, "FY15", "2016-03-03"),
        f("2016-12-31", 11, "FY16", "2017-02-23"),
    ]})
    filings = list_original_10ks(cf)
    assert filings[2015].accession == "FY15"
    assert filings[2016].accession == "FY16"


def test_prior_year_from_same_filing():
    cf = two_filings_cf()
    cf["facts"]["us-gaap"]["Revenues"]["units"]["USD"].append(
        f("2015-12-31", 750, "Z-2015", "2016-02-20", start="2015-01-01"))
    _, prev = extract_pair(cf, list_original_10ks(cf)[2016])
    assert prev.revenue == 800
    assert prev.total_assets == 4000


def test_tag_fallback():
    cf = two_filings_cf("RevenueFromContractWithCustomerExcludingAssessedTax")
    cur, _ = extract_pair(cf, list_original_10ks(cf)[2016])
    assert cur.revenue == 1000


def test_missing_optional_defaults_zero():
    cf = two_filings_cf()
    cur, prev = extract_pair(cf, list_original_10ks(cf)[2016])
    assert cur.securities == 0.0 and prev.securities == 0.0
    assert cur.long_term_debt == 0.0
    assert cur.sga is None


def test_sga_from_selling_plus_ga_when_no_total():
    cf = two_filings_cf()
    g = cf["facts"]["us-gaap"]
    g["SellingAndMarketingExpense"] = {"units": {"USD": [f("2016-12-31", 30, A, "2017-02-20", start="2016-01-01")]}}
    g["GeneralAndAdministrativeExpense"] = {"units": {"USD": [f("2016-12-31", 20, A, "2017-02-20", start="2016-01-01")]}}
    cur, _ = extract_pair(cf, list_original_10ks(cf)[2016])
    assert cur.sga == 50


def test_sga_ga_only_when_no_selling_line():
    cf = two_filings_cf()
    cf["facts"]["us-gaap"]["GeneralAndAdministrativeExpense"] = {
        "units": {"USD": [f("2016-12-31", 20, A, "2017-02-20", start="2016-01-01")]}}
    cur, _ = extract_pair(cf, list_original_10ks(cf)[2016])
    assert cur.sga == 20


def test_ignores_10q():
    cf = two_filings_cf()
    cf["facts"]["us-gaap"]["Assets"]["units"]["USD"].append(
        f("2016-12-31", 1, "Q-early", "2017-01-15", form="10-Q"))
    assert list_original_10ks(cf)[2016].accession == A


def test_market_value_from_public_float():
    cf = two_filings_cf()
    cf["facts"]["dei"] = {"EntityPublicFloat": {"units": {"USD": [f("2016-06-30", 777, A, "2017-02-20")]}}}
    cur, _ = extract_pair(cf, list_original_10ks(cf)[2016])
    assert cur.market_value_equity == 777
