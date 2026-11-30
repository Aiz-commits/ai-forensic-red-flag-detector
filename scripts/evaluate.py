"""Score the fixed detectors on the test-year rows and write results/evaluation.csv + summary.json."""
import json
from pathlib import Path

import pandas as pd

from forensic.evaluate import evaluate

RESULTS = Path("results")


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    panel = pd.read_csv("data/processed/panel.csv")
    tests = panel[panel.is_test_year == True]  # noqa: E712
    ai_path = RESULTS / "ai_scores.json"
    ai = json.loads(ai_path.read_text()) if ai_path.exists() else None
    df, summary = evaluate(tests, ai)
    df.to_csv(RESULTS / "evaluation.csv", index=False)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2))
    for det, s in summary.items():
        print(f"{det:13s} frauds flagged {s['frauds_flagged']} of {s['frauds_total']} | "
              f"peers flagged {s['peers_flagged']} of {s['peers_total']} | not computable {s['not_computable']}")


if __name__ == "__main__":
    main()
