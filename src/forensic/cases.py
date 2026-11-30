"""Load the test set: SEC-charged fraud companies and their matched honest peers."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal

COLUMNS = ["ticker", "cik", "name", "sic", "role", "pair_id", "manipulated_years",
           "disclosure_date", "source_url", "notes"]


@dataclass(frozen=True)
class Case:
    ticker: str
    cik: int
    name: str
    sic: int
    role: Literal["fraud", "peer"]
    pair_id: int
    manipulated_years: tuple[int, int]
    disclosure_date: date
    source_url: str
    notes: str


def load_cases(path: Path = Path("data/cases.csv")) -> list[Case]:
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    cases = []
    for r in rows:
        if r["role"] not in ("fraud", "peer"):
            raise ValueError(f"bad role {r['role']!r} for {r['ticker']}")
        first, last = (int(x) for x in r["manipulated_years"].split("-"))
        cases.append(Case(r["ticker"], int(r["cik"]), r["name"], int(r["sic"]), r["role"],
                          int(r["pair_id"]), (first, last), date.fromisoformat(r["disclosure_date"]),
                          r["source_url"], r["notes"]))
    return cases
