"""Build the company x year score panel (test year + up to 4 years before)."""
from __future__ import annotations

import pandas as pd

from forensic.cases import Case
from forensic.facts import FilingRef, extract_pair, list_original_10ks
from forensic.scores import altman_z, beneish, trend_metrics

YEARS_BACK = 4


def test_year(case: Case, filings: dict[int, FilingRef]) -> int | None:
    """Latest fiscal year inside the fraud years whose original 10-K was filed before disclosure."""
    first, last = case.manipulated_years
    ok = [fy for fy, ref in filings.items() if first <= fy <= last and ref.filed < case.disclosure_date]
    return max(ok) if ok else None


test_year.__test__ = False  # not a pytest test despite the name


def _companyfacts(client, cik: int) -> dict:
    return client.get_json(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")


def _rows(case: Case, filings: dict[int, FilingRef], year: int, cf: dict) -> list[dict]:
    rows = []
    for fy in range(year - YEARS_BACK, year + 1):
        ref = filings.get(fy)
        if ref is None:
            continue
        cur, prev = extract_pair(cf, ref)
        row = {"ticker": case.ticker, "role": case.role, "pair_id": case.pair_id, "fiscal_year": fy,
               "is_test_year": fy == year, "accession": ref.accession, "filed": ref.filed.isoformat()}
        row.update(beneish(cur, prev))
        row.update(altman_z(cur))
        row.update(trend_metrics(cur, prev))
        rows.append(row)
    return rows


def build_panel(cases: list[Case], client) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, excluded = [], []
    by_pair: dict[int, dict[str, Case]] = {}
    for c in cases:
        by_pair.setdefault(c.pair_id, {})[c.role] = c

    for pair_id in sorted(by_pair):
        fraud, peer = by_pair[pair_id].get("fraud"), by_pair[pair_id].get("peer")
        try:
            fraud_cf = _companyfacts(client, fraud.cik)
            fraud_filings = list_original_10ks(fraud_cf)
            year = test_year(fraud, fraud_filings)
            if year is None:
                raise ValueError("no original 10-K inside fraud years filed before first warning")
        except Exception as exc:  # noqa: BLE001 - every reason is logged, nothing silently dropped
            excluded.append({"ticker": fraud.ticker, "reason": f"fraud case unusable: {exc}"})
            if peer:
                excluded.append({"ticker": peer.ticker, "reason": f"pair {pair_id} fraud excluded"})
            continue
        pair_rows = _rows(fraud, fraud_filings, year, fraud_cf)
        if peer:
            try:
                peer_cf = _companyfacts(client, peer.cik)
                peer_filings = list_original_10ks(peer_cf)
                if year not in peer_filings:
                    raise ValueError(f"peer has no original 10-K for {year}")
                pair_rows += _rows(peer, peer_filings, year, peer_cf)
            except Exception as exc:  # noqa: BLE001
                excluded += [{"ticker": peer.ticker, "reason": f"peer unusable: {exc}"},
                             {"ticker": fraud.ticker, "reason": f"pair {pair_id} peer excluded"}]
                continue
        rows += pair_rows

    return pd.DataFrame(rows), pd.DataFrame(excluded, columns=["ticker", "reason"])
