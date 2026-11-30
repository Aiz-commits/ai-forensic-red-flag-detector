"""Beneish M-Score, Altman Z-Score and simple trend metrics. Missing data -> None, never guessed."""
from __future__ import annotations

from forensic.facts import Statement

M_THRESHOLD = -1.78   # M above this = "possible manipulator" flag
Z_DISTRESS = 1.81     # Z below this = "distress zone"

M_WEIGHTS = {"DSRI": 0.920, "GMI": 0.528, "AQI": 0.404, "SGI": 0.892, "DEPI": 0.115,
             "SGAI": -0.172, "TATA": 4.679, "LVGI": -0.327}
M_CONSTANT = -4.84


def _div(a, b):
    if a is None or b is None or b == 0:
        return None
    return a / b


def _sub(a, b):
    return None if a is None or b is None else a - b


def _sum(*xs):
    return None if any(x is None for x in xs) else sum(xs)


def _gross_margin(s: Statement):
    return _div(_sub(s.revenue, s.cogs), s.revenue)


def _asset_quality(s: Statement):
    hard = _div(_sum(s.current_assets, s.ppe_net, s.securities), s.total_assets)
    return None if hard is None else 1 - hard


def _dep_rate(s: Statement):
    return _div(s.depreciation, _sum(s.depreciation, s.ppe_net))


def _leverage(s: Statement):
    return _div(_sum(s.current_liabilities, s.long_term_debt), s.total_assets)


def beneish(cur: Statement, prev: Statement) -> dict:
    c = {
        "DSRI": _div(_div(cur.receivables, cur.revenue), _div(prev.receivables, prev.revenue)),
        "GMI": _div(_gross_margin(prev), _gross_margin(cur)),
        "AQI": _div(_asset_quality(cur), _asset_quality(prev)),
        "SGI": _div(cur.revenue, prev.revenue),
        "DEPI": _div(_dep_rate(prev), _dep_rate(cur)),
        "SGAI": _div(_div(cur.sga, cur.revenue), _div(prev.sga, prev.revenue)),
        "LVGI": _div(_leverage(cur), _leverage(prev)),
        "TATA": _div(_sub(cur.net_income, cur.cfo), cur.total_assets),
    }
    # Soft components: if the company does not report that line in EITHER year, treat the index as
    # neutral (1.0 = "no change"), a common convention in Beneish replications. Core ones never.
    soft = {"GMI": ("cogs",), "SGAI": ("sga",), "DEPI": ("depreciation",)}
    neutral = []
    for comp, items in soft.items():
        if c[comp] is None and all(getattr(s, i) is None for s in (cur, prev) for i in items):
            c[comp] = 1.0
            neutral.append(comp)
    if any(v is None for v in c.values()):
        c["m_score"], c["m_flag"] = None, None
    else:
        m = M_CONSTANT + sum(M_WEIGHTS[k] * v for k, v in c.items())
        c["m_score"], c["m_flag"] = m, m > M_THRESHOLD
    c["neutralised"] = ",".join(neutral)
    return c


def altman_z(s: Statement) -> dict:
    parts = [
        (1.2, _div(_sub(s.current_assets, s.current_liabilities), s.total_assets)),
        (1.4, _div(s.retained_earnings, s.total_assets)),
        (3.3, _div(s.ebit, s.total_assets)),
        (0.6, _div(s.market_value_equity, s.total_liabilities)),
        (1.0, _div(s.revenue, s.total_assets)),
    ]
    if any(v is None for _, v in parts):
        return {"z_score": None, "z_distress": None}
    z = sum(w * v for w, v in parts)
    return {"z_score": z, "z_distress": z < Z_DISTRESS}


def trend_metrics(cur: Statement, prev: Statement) -> dict:
    def dso(s):
        r = _div(s.receivables, s.revenue)
        return None if r is None else r * 365

    dio_ratio = _div(cur.inventory, cur.cogs)
    sga_pct = _div(cur.sga, cur.revenue)
    growth = _div(cur.revenue, prev.revenue)
    return {
        "revenue_growth": None if growth is None else growth - 1,
        "gross_margin": _gross_margin(cur),
        "gross_margin_prev": _gross_margin(prev),
        "dso": dso(cur),
        "dso_prev": dso(prev),
        "dio": None if dio_ratio is None else dio_ratio * 365,
        "cash_conversion": _div(cur.cfo, cur.net_income),
        "accruals_ratio": _div(_sub(cur.net_income, cur.cfo), cur.total_assets),
        "sga_pct_revenue": sga_pct,
    }
