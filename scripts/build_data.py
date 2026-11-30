"""Pull SEC data for every case and write data/processed/panel.csv + excluded.csv.

Needs env var SEC_USER_AGENT (your contact, required by the SEC). Run from the project root:
    .venv\\Scripts\\python scripts/build_data.py
"""
from pathlib import Path

from forensic.cases import load_cases
from forensic.pipeline import build_panel
from forensic.sec_client import SecClient

OUT = Path("data/processed")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    panel, excluded = build_panel(load_cases(), SecClient.from_env())
    panel.to_csv(OUT / "panel.csv", index=False)
    excluded.to_csv(OUT / "excluded.csv", index=False)
    tests = panel[panel.is_test_year]
    print(f"panel rows: {len(panel)}; test-year rows: {len(tests)}; excluded: {len(excluded)}")
    cols = ["ticker", "role", "fiscal_year", "m_score", "m_flag", "z_score", "z_distress"]
    print(tests[cols].to_string(index=False))
    if not excluded.empty:
        print(excluded.to_string(index=False))


if __name__ == "__main__":
    main()
