"""Get the MD&A section (10-K Item 7) as plain text, and anonymise company names."""
from __future__ import annotations

import re

from bs4 import BeautifulSoup

MIN_WORDS = 500
_START = re.compile(r"item\s*7\s*[\.\:\-–—]?\s*management", re.I)
_END = re.compile(r"item\s*7a\b|item\s*8\s*[\.\:\-–—]?\s*(consolidated\s+)?financial", re.I)


_C1_TO_CP1252 = {i: bytes([i]).decode("cp1252", errors="ignore") or " " for i in range(0x80, 0xA0)}


def html_to_text(html: str) -> str:
    # Old filings write quotes as &#147; etc. -> C1 control chars; map them to their Windows-1252 meaning.
    text = BeautifulSoup(html, "lxml").get_text(" ").translate(_C1_TO_CP1252)
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


_QUOTES = "\"“”"
_XREF = re.compile(r"\b(see|in|under|with|and)\s*$", re.I)
_OTHER_ITEMS = re.compile(r"item\s*1a\s*[\.\:\-–—]?\s*risk\s+factors|item\s*2\s*[\.\:\-–—]?\s*properties", re.I)


def _quoted(text: str, pos: int) -> bool:
    """True if the match at pos is a mention (in quotes, or after 'see'/'in'/...), not a heading."""
    before = text[max(0, pos - 12): pos]
    return any(q in before[-2:] for q in _QUOTES) or bool(_XREF.search(before))


def _next_heading(text: str, pos: int) -> int | None:
    """Next real Item 7A/8 heading; skip quoted cross-references like '"Item 8. Financial ... Data."'."""
    for e in _END.finditer(text, pos):
        before = text[max(0, e.start() - 2): e.start()]
        if any(q in before for q in _QUOTES):
            continue
        return e.start()
    return None


def extract_mdna(html: str) -> str:
    """Longest 'Item 7 ... Item 7A/8' span, so a table-of-contents line is never picked."""
    text = html_to_text(html)
    best = ""
    for m in _START.finditer(text):
        if _quoted(text, m.start()):
            continue  # a mention like 'see "Item 7. Management's ..."', not the heading
        end = _next_heading(text, m.end())
        chunk = text[m.start(): end if end is not None else len(text)]
        if any(not _quoted(chunk, o.start()) for o in _OTHER_ITEMS.finditer(chunk)):
            continue  # span swallowed a real Risk Factors / Properties heading: not the MD&A
        if len(chunk) > len(best):
            best = chunk
    if len(best.split()) < MIN_WORDS:
        raise ValueError(f"MD&A not found or too short ({len(best.split())} words)")
    return best.strip()


def anonymize(text: str, names: list[str]) -> str:
    for name in sorted({n for n in names if n}, key=len, reverse=True):
        text = re.sub(rf"(?<!\w){re.escape(name)}(?!\w)", "the Company", text, flags=re.I)
    return text


def filing_html_url(client, cik: int, accession: str) -> str:
    sub = client.get_json(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
    tables = [sub["filings"]["recent"]] + [
        client.get_json("https://data.sec.gov/submissions/" + f["name"]) for f in sub["filings"].get("files", [])]
    for t in tables:
        for accn, doc in zip(t["accessionNumber"], t["primaryDocument"]):
            if accn == accession:
                return f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}/{doc}"
    raise ValueError(f"accession {accession} not found for CIK {cik}")
