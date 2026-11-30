from collections import Counter

import pytest

from forensic.cases import load_cases


@pytest.fixture(scope="module")
def cases():
    return load_cases()


def test_ten_pairs(cases):
    roles = Counter(c.role for c in cases)
    assert roles == {"fraud": 10, "peer": 10}
    for pid in {c.pair_id for c in cases}:
        assert sorted(c.role for c in cases if c.pair_id == pid) == ["fraud", "peer"]


def test_no_financials(cases):
    assert not [c.ticker for c in cases if 6000 <= c.sic <= 6799]


def test_fraud_sources_are_sec(cases):
    assert all("sec.gov" in c.source_url for c in cases if c.role == "fraud")


def test_peers_same_sic_2digit(cases):
    fraud = {c.pair_id: c for c in cases if c.role == "fraud"}
    for p in (c for c in cases if c.role == "peer"):
        assert p.sic // 100 == fraud[p.pair_id].sic // 100, p.ticker


def test_years_in_range(cases):
    assert all(c.manipulated_years[0] >= 2010 for c in cases)
