"""Keeps real company names off the public pages."""
from __future__ import annotations

import re

import pandas as pd

# Other real names that appear inside the AI quotes and would reveal the hidden company.
LINKED_NAMES = ("Arthrex", "Stryker", "19th Capital", "AvKARE", "Stability", "Algovita", "Aleva", "Integer",
                "Ablecom", "NESA")


def hidden_labels(cases: pd.DataFrame) -> dict[str, str]:
    """Ticker -> 'Company 07 (honest peer)'. The app shows these instead of real names."""
    return {r.ticker: f"Company {i:02d} ({'SEC-charged fraud' if r.role == 'fraud' else 'honest peer'})"
            for i, r in enumerate(cases.itertuples(), 1)}


def hide_names(text: str) -> str:
    """Replace linked real names in a displayed text with [name hidden]."""
    return re.sub(r"\b(" + "|".join(map(re.escape, LINKED_NAMES)) + r")\b", "[name hidden]", text)
