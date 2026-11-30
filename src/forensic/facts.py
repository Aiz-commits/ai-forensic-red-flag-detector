"""Read financial statement items from SEC companyfacts, as ORIGINALLY reported.

Rule: for a fiscal year, use the first 10-K filed for that period; both the current
year and the prior year (comparative column) come from that same filing.
Facts are matched on accession + period end date, never on the companyfacts `fy` field.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

TAGS: dict[str, list[str]] = {
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                "SalesRevenueNet", "SalesRevenueGoodsNet", "SalesRevenueServicesNet"],
    "cogs": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold", "CostOfServices",
             "CostOfServicesExcludingDepreciationDepletionAndAmortization"],
    "sga": ["SellingGeneralAndAdministrativeExpense"],
    "depreciation": ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization", "Depreciation",
                     "DepreciationAmortizationAndAccretionNet"],
    "net_income": ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"],
    "cfo": ["NetCashProvidedByUsedInOperatingActivities",
            "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "receivables": ["AccountsReceivableNetCurrent", "ReceivablesNetCurrent",
                    "AccountsNotesAndLoansReceivableNetCurrent", "AccountsAndOtherReceivablesNetCurrent"],
    "inventory": ["InventoryNet"],
    "current_assets": ["AssetsCurrent"],
    "ppe_net": ["PropertyPlantAndEquipmentNet"],
    "securities": ["MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesCurrent", "ShortTermInvestments"],
    "total_assets": ["Assets"],
    "current_liabilities": ["LiabilitiesCurrent"],
    "long_term_debt": ["LongTermDebtNoncurrent", "LongTermDebt"],
    "total_liabilities": ["Liabilities"],
    "retained_earnings": ["RetainedEarningsAccumulatedDeficit", "RetainedEarningsUnappropriated"],
    "ebit": ["OperatingIncomeLoss"],
}
FLOW_ITEMS = {"revenue", "cogs", "sga", "depreciation", "net_income", "cfo", "ebit"}
DEFAULT_ZERO = {"securities", "long_term_debt"}


@dataclass
class Statement:
    revenue: float | None = None
    cogs: float | None = None
    sga: float | None = None
    depreciation: float | None = None
    net_income: float | None = None
    cfo: float | None = None
    receivables: float | None = None
    inventory: float | None = None
    current_assets: float | None = None
    ppe_net: float | None = None
    securities: float | None = None
    total_assets: float | None = None
    current_liabilities: float | None = None
    long_term_debt: float | None = None
    total_liabilities: float | None = None
    retained_earnings: float | None = None
    ebit: float | None = None
    market_value_equity: float | None = None


@dataclass(frozen=True)
class FilingRef:
    accession: str
    filed: date
    period_end: date

    @property
    def fiscal_year(self) -> int:
        # 52/53-week years can end in early January: label by the year most of the period fell in.
        return (self.period_end - timedelta(days=90)).year


def _d(s: str) -> date:
    return date.fromisoformat(s)


def _usd(cf: dict, taxonomy: str, tag: str) -> list[dict]:
    return cf.get("facts", {}).get(taxonomy, {}).get(tag, {}).get("units", {}).get("USD", [])


def list_original_10ks(companyfacts: dict) -> dict[int, FilingRef]:
    by_accn: dict[str, FilingRef] = {}
    for fact in _usd(companyfacts, "us-gaap", "Assets"):
        if fact.get("form") != "10-K":
            continue
        end, accn = _d(fact["end"]), fact["accn"]
        old = by_accn.get(accn)
        if old is None or end > old.period_end:
            by_accn[accn] = FilingRef(accn, _d(fact["filed"]), end)
    result: dict[int, FilingRef] = {}
    for ref in sorted(by_accn.values(), key=lambda r: r.filed):
        result.setdefault(ref.fiscal_year, ref)
    return result


def _matches(fact: dict, accn: str, target_end: date, flow: bool, exact: bool) -> bool:
    if fact.get("accn") != accn or fact.get("form") != "10-K":
        return False
    end = _d(fact["end"])
    if exact:
        if end != target_end:
            return False
    elif abs((end - target_end).days) > 20:
        return False
    if flow:
        if "start" not in fact:
            return False
        return 330 <= (end - _d(fact["start"])).days <= 400
    return "start" not in fact


def _value(cf: dict, tags: list[str], accn: str, end: date, flow: bool, exact: bool,
           taxonomy: str = "us-gaap") -> float | None:
    for tag in tags:
        for fact in _usd(cf, taxonomy, tag):
            if _matches(fact, accn, end, flow, exact):
                return float(fact["val"])
    return None


def _statement(cf: dict, filing: FilingRef, end: date, exact: bool) -> Statement:
    st = Statement()
    for item, tags in TAGS.items():
        val = _value(cf, tags, filing.accession, end, item in FLOW_ITEMS, exact)
        if val is None and item in DEFAULT_ZERO:
            val = 0.0
        setattr(st, item, val)
    if st.sga is None:  # no combined SG&A line: selling + G&A (G&A alone if no selling line)
        ga = _value(cf, ["GeneralAndAdministrativeExpense"], filing.accession, end, True, exact)
        selling = _value(cf, ["SellingAndMarketingExpense", "SellingExpense"], filing.accession, end, True, exact)
        if ga is not None:
            st.sga = ga + (selling or 0.0)
    if st.total_liabilities is None:
        total = _value(cf, ["LiabilitiesAndStockholdersEquity"], filing.accession, end, False, exact)
        equity = _value(cf, ["StockholdersEquity"], filing.accession, end, False, exact)
        if total is not None and equity is not None:
            st.total_liabilities = total - equity
    return st


def _public_float(cf: dict, accn: str) -> float | None:
    for fact in _usd(cf, "dei", "EntityPublicFloat"):
        if fact.get("accn") == accn:
            return float(fact["val"])
    return None


def extract_pair(companyfacts: dict, filing: FilingRef) -> tuple[Statement, Statement]:
    current = _statement(companyfacts, filing, filing.period_end, exact=True)
    current.market_value_equity = _public_float(companyfacts, filing.accession)
    prior = _statement(companyfacts, filing, filing.period_end - timedelta(days=365), exact=False)
    return current, prior


__all__ = ["Statement", "FilingRef", "list_original_10ks", "extract_pair", "TAGS"]
