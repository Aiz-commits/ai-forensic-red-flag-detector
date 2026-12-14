"""Check AI output: quotes must exist word-for-word in the MD&A it read; scores clamped; labels fixed."""
from __future__ import annotations

import re

PATTERNS = {"channel_stuffing", "premature_revenue_recognition", "capitalized_expenses",
            "related_party_transactions", "inventory_obsolescence_hiding",
            "receivables_quality_deterioration", "off_balance_sheet_concealment",
            "cookie_jar_reserves", "round_tripping", "none_yet"}
_QUOTE_MAP = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'",
                            "–": "-", "—": "-", "\xa0": " ",
                            "\x91": "'", "\x92": "'", "\x93": '"', "\x94": '"'})


def normalise(s: str) -> str:
    return re.sub(r"\s+", " ", s.translate(_QUOTE_MAP)).strip().lower()


def _clamp(v, lo=1, hi=10) -> int:
    return max(lo, min(hi, int(round(float(v)))))


def validate_ai_output(raw: dict, mdna_text: str) -> tuple[dict, list[str]]:
    if raw.get("text_risk_score") is None:
        raise ValueError("AI output has no text_risk_score")
    haystack = normalise(mdna_text)
    gaps, dropped, log = [], [], []
    for g in raw.get("gaps", []):
        quote = str(g.get("management_quote", ""))
        if not quote or normalise(quote) not in haystack:
            dropped.append(quote)
            log.append(f"dropped quote not found in MD&A: {quote!r}")
            continue
        g = dict(g)
        g["severity"] = _clamp(g.get("severity", 1))
        if g.get("pattern") not in PATTERNS:
            g["pattern"] = "none_yet"
        gaps.append(g)
    if dropped and not gaps:
        raise ValueError(f"every quote was dropped ({len(dropped)}); the score has no verified support")
    clean = {"gaps": gaps, "text_risk_score": _clamp(raw["text_risk_score"]),
             "summary": str(raw.get("summary", "")), "dropped": dropped}
    return clean, log
