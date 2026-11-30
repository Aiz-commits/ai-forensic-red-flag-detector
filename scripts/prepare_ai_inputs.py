"""Build blind AI input files: prompt + trend metrics + anonymised MD&A (no name, no role, no M/Z score).

Writes data/text/<ticker>_<year>.txt (original MD&A), data/ai_inputs/C01.md..., and the secret
key data/ai_inputs/_key.csv (git-ignored until the AI runs are finished).
"""
import csv
import random
import re
from pathlib import Path

import pandas as pd

from forensic.cases import load_cases
from forensic.mdna import anonymize, extract_mdna, filing_html_url
from forensic.sec_client import SecClient

TEXT, INPUTS = Path("data/text"), Path("data/ai_inputs")
MAX_WORDS = 20000
METRICS = [("revenue_growth", "Revenue growth vs prior year", "pct"),
           ("gross_margin", "Gross margin (this year)", "pct"), ("gross_margin_prev", "Gross margin (prior year)", "pct"),
           ("dso", "Days sales outstanding (this year)", "days"), ("dso_prev", "Days sales outstanding (prior year)", "days"),
           ("dio", "Days inventory outstanding", "days"), ("cash_conversion", "Cash from operations / net income", "x"),
           ("accruals_ratio", "(Net income - cash from operations) / total assets", "pct"),
           ("sga_pct_revenue", "SG&A as % of revenue", "pct")]
# Extra brand words that would reveal the company (besides legal name and ticker).
ALIASES = {"KHC": ["Kraft Heinz", "Kraft", "Heinz"], "PEP": ["PepsiCo", "Pepsi"], "MDXG": ["MiMedx"],
           "NVTR": ["Nuvectra"], "SMCI": ["Super Micro", "Supermicro"], "FIT": ["Fitbit"],
           "SNCR": ["Synchronoss"], "EPAM": ["EPAM"], "CGI": ["Celadon"], "KNX": ["Knight"],
           "ICON": ["Iconix"], "WWW": ["Wolverine"], "TNGO": ["Tangoe"], "SEAC": ["SeaChange"],
           "OSIR": ["Osiris"], "LADX": ["CytRx", "LadRx"], "SCOR": ["comScore"], "LQDT": ["Liquidity Services"],
           "RRTS": ["Roadrunner"], "HUBG": ["Hub Group"]}


def fmt(value, kind):
    if value is None or pd.isna(value):
        return "not available"
    return {"pct": f"{value * 100:.1f}%", "days": f"{value:.0f} days", "x": f"{value:.2f}x"}[kind]


def legal_names(name: str) -> list[str]:
    base = re.sub(r"\(.*?\)", "", name).strip()
    short = re.sub(r",?\s+(Inc|Corp|Co|Corporation|Company|Ltd|Group Inc)\.?$", "", base, flags=re.I).strip()
    return [base, short]


def main() -> None:
    TEXT.mkdir(parents=True, exist_ok=True)
    INPUTS.mkdir(parents=True, exist_ok=True)
    prompt = Path("prompts/forensic_v1.md").read_text(encoding="utf-8")
    client = SecClient.from_env()
    cases = {c.ticker: c for c in load_cases()}
    panel = pd.read_csv("data/processed/panel.csv")
    tests = panel[panel.is_test_year == True].to_dict("records")  # noqa: E712
    random.Random(42).shuffle(tests)
    key, problems = [], []
    for i, row in enumerate(tests, start=1):
        blind = f"C{i:02d}"
        case = cases[row["ticker"]]
        try:
            html = client.get_text(filing_html_url(client, case.cik, row["accession"]))
            mdna = extract_mdna(html)
        except Exception as exc:  # noqa: BLE001 - logged, never guessed
            problems.append((row["ticker"], str(exc)))
            continue
        (TEXT / f"{case.ticker}_{row['fiscal_year']}.txt").write_text(mdna, encoding="utf-8")
        words = mdna.split()
        note = "" if len(words) <= MAX_WORDS else f"\n[MD&A truncated to the first {MAX_WORDS} words]\n"
        anon = anonymize(" ".join(words[:MAX_WORDS]), legal_names(case.name) + [case.ticker] + ALIASES.get(case.ticker, []))
        table = "\n".join(f"| {label} | {fmt(row.get(col), kind)} |" for col, label, kind in METRICS)
        body = (f"{prompt}\n\n---\n\n## Trend metrics (computed by Python from the annual report)\n\n"
                f"| Metric | Value |\n|---|---|\n{table}\n\n## MD&A text\n{note}\n{anon}\n")
        (INPUTS / f"{blind}.md").write_text(body, encoding="utf-8")
        key.append({"blind_id": blind, "ticker": case.ticker, "fiscal_year": row["fiscal_year"]})
    with open(INPUTS / "_key.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["blind_id", "ticker", "fiscal_year"])
        w.writeheader()
        w.writerows(key)
    print(f"blind inputs written: {len(key)}; problems: {problems}")


if __name__ == "__main__":
    main()
