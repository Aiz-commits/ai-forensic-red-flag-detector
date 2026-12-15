"""Plain loaders for the app (no Streamlit import, so they are unit-testable)."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def load_summary() -> dict:
    return json.loads((ROOT / "results" / "summary.json").read_text())


def load_evaluation() -> pd.DataFrame:
    return pd.read_csv(ROOT / "results" / "evaluation.csv")


def load_panel() -> pd.DataFrame:
    return pd.read_csv(ROOT / "data" / "processed" / "panel.csv")


def load_cases() -> pd.DataFrame:
    return pd.read_csv(ROOT / "data" / "cases.csv")


def company_choices(cases: pd.DataFrame, panel: pd.DataFrame, ev: pd.DataFrame) -> list[str]:
    """Tickers the Company page can show: a test-year row in the panel and a row in the evaluation.
    A company excluded by the pipeline has neither, so it is left out instead of crashing the page."""
    ok = set(panel.loc[panel.is_test_year == True, "ticker"]) & set(ev.ticker)  # noqa: E712
    return [t for t in cases.ticker if t in ok]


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


def load_ai(ticker: str, year: int) -> dict | None:
    path = ROOT / "data" / "ai" / f"{ticker}_{year}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

