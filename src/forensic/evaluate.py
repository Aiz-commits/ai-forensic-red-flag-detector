"""Evaluate the fixed detectors. Rules were fixed BEFORE looking at any result (see README)."""
from __future__ import annotations

import pandas as pd

AI_FLAG = 7        # AI alone flags at text_risk_score >= 7
AI_AND = 5         # combined AND: formula flag AND AI >= 5
DETECTORS = ["formulas", "ai", "combined_or", "combined_and"]


def _b(v):
    """Normalise pandas/CSV truthy values to True/False/None."""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, str):
        return {"true": True, "false": False}.get(v.lower())
    return bool(v)


def _formula(m_flag, z_distress):
    vals = [_b(m_flag), _b(z_distress)]
    if all(v is None for v in vals):
        return None
    return any(v is True for v in vals)


def evaluate(test_rows: pd.DataFrame, ai_scores: dict[str, int] | None = None) -> tuple[pd.DataFrame, dict]:
    ai_scores = ai_scores or {}
    out = []
    for r in test_rows.to_dict("records"):
        formula = _formula(r.get("m_flag"), r.get("z_distress"))
        ai = ai_scores.get(r["ticker"])
        ai_flag = None if ai is None else ai >= AI_FLAG
        # Three-valued logic: a side that is unknown (None) only decides the result when it must.
        if formula is True or (ai is not None and ai >= AI_FLAG):
            c_or = True
        elif formula is None or ai is None:
            c_or = None
        else:
            c_or = False
        if formula is False or (ai is not None and ai < AI_AND):
            c_and = False
        elif formula is None or ai is None:
            c_and = None
        else:
            c_and = True
        out.append({"ticker": r["ticker"], "role": r["role"], "formula_flag": formula, "ai_score": ai,
                    "ai_flag": ai_flag, "combined_or": c_or, "combined_and": c_and})
    df = pd.DataFrame(out, columns=["ticker", "role", "formula_flag", "ai_score", "ai_flag",
                                    "combined_or", "combined_and"])
    df = df.astype(object).where(df.notna(), None)

    summary = {}
    for det, col in zip(DETECTORS, ["formula_flag", "ai_flag", "combined_or", "combined_and"]):
        known = df[df[col].notna()]
        summary[det] = {
            "frauds_flagged": int((known[known.role == "fraud"][col] == True).sum()),  # noqa: E712
            "frauds_total": int((known.role == "fraud").sum()),
            "peers_flagged": int((known[known.role == "peer"][col] == True).sum()),  # noqa: E712
            "peers_total": int((known.role == "peer").sum()),
            "not_computable": int(df[col].isna().sum()),
        }
    return df, summary
