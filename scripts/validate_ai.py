"""Validate blind AI outputs and map them back to companies.

Quotes are checked against the exact (anonymised) MD&A text the AI read inside data/ai_inputs/Cxx.md.
Writes data/ai/<ticker>_<year>.json, results/ai_scores.json and results/ai_validation_log.txt.
"""
import csv
import json
import re
from pathlib import Path

from forensic.ai_check import validate_ai_output

INPUTS, RAW, OUT, RESULTS = Path("data/ai_inputs"), Path("data/ai/raw"), Path("data/ai"), Path("results")
MARKER = "## MD&A text"


def parse_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    return json.loads(text[text.find("{"): text.rfind("}") + 1])


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    with open(INPUTS / "_key.csv", encoding="utf-8") as fh:
        key = list(csv.DictReader(fh))
    scores, log, dropped_total = {}, [], 0
    for row in key:
        blind, ticker, year = row["blind_id"], row["ticker"], row["fiscal_year"]
        raw_path = RAW / f"{blind}.json"
        if not raw_path.exists():
            log.append(f"{blind} {ticker}: no AI output")
            continue
        mdna = (INPUTS / f"{blind}.md").read_text(encoding="utf-8").split(MARKER, 1)[1]
        try:
            clean, lines = validate_ai_output(parse_json(raw_path.read_text(encoding="utf-8")), mdna)
        except Exception as exc:  # noqa: BLE001 - logged, company gets no AI score
            log.append(f"{blind} {ticker}: invalid output ({exc})")
            continue
        clean.update(blind_id=blind, prompt_version="forensic_v1")
        (OUT / f"{ticker}_{year}.json").write_text(json.dumps(clean, indent=2), encoding="utf-8")
        scores[ticker] = clean["text_risk_score"]
        dropped_total += len(clean["dropped"])
        log += [f"{blind} {ticker}: {line}" for line in lines]
    (RESULTS / "ai_scores.json").write_text(json.dumps(scores, indent=2))
    (RESULTS / "ai_validation_log.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
    print(f"AI scores: {len(scores)} of {len(key)}; quotes dropped: {dropped_total}")
    print("\n".join(log))


if __name__ == "__main__":
    main()
