# AI Forensic Red-Flag Detector

**Live app:** https://ai-forensic-red-flags.streamlit.app

**Question:** do two classic accounting formulas (Beneish M-Score, Altman Z-Score) and a **blind, quote-verified
AI reading** of management's own words flag companies that the SEC later charged with accounting fraud more
often than similar honest companies?

Each company is scored on the **last annual report filed before the first public warning sign**, using numbers
**as originally reported** (not later restatements). All data is free, from SEC EDGAR.

## Result

Rules were fixed **before** looking at any result (see below).

| Detector | Fraud companies flagged | Honest peers flagged | Not computable |
|---|---|---|---|
| Formulas only (M-Score > −1.78 or Z-Score < 1.81) | **5 of 10** | **2 of 9** | 1 |
| AI only (text risk score ≥ 7) | 1 of 10 | 0 of 10 | 0 |
| Either flags (formula OR AI ≥ 7) | 5 of 10 | 2 of 9 | 1 |
| Both flag (formula AND AI ≥ 5) | 4 of 10 | 2 of 10 | 0 |

*Exploratory (not a pre-set rule):* the AI's average risk score was about 5.0 for fraud companies vs 3.3 for
honest peers — it ranked frauds higher, but rarely high enough to cross the strict ≥ 7 cutoff.

**Honest reading:** in this small sample the formulas flagged frauds more often than peers (5/10 vs 2/9), and the
AI added little on its own. This is a warning-sign screen, not a fraud detector.

## The companies

10 companies the SEC charged over financial reporting (Kraft Heinz, MiMedx, Super Micro Computer, Synchronoss,
Celadon, Iconix, Tangoe, Osiris, comScore, Roadrunner), each with an SEC press release or order in
[`data/cases.csv`](data/cases.csv), and 10 peers in the same industry code with the closest total assets in the
same year and no SEC accounting action found (PepsiCo, Nuvectra, Fitbit, EPAM, Knight Transportation, Wolverine
World Wide, SeaChange, LadRx/CytRx, Liquidity Services, Hub Group). Banks and insurers are excluded.

## Method

1. **Test year** = latest fiscal year inside the SEC-described fraud years whose original 10-K was filed before the
   first EDGAR warning: an 8-K Item 4.02 (non-reliance) or a late-filing notice (NT 10-K/10-Q) where the report
   then really came late (not filed within the 15/5-day grace period). Peers use their pair's year.
2. **Numbers** from SEC `companyfacts` XBRL, taken from the first 10-K filed for that year (current and prior
   year from the same filing). Fiscal year = year in which most of the period falls (handles 52/53-week years).
3. **Beneish M-Score** (8 ratios) and **Altman Z-Score** (5 ratios) in Python, unit-tested against a
   hand-calculated example. Missing core data → "not computable", never guessed. If a company never reports a line
   in either year (e.g. truckers have no cost-of-goods line), the soft components GMI/SGAI/DEPI are set to neutral
   1.0 — a common Beneish convention — and listed per company.
4. **Blind AI reading:** the MD&A section is extracted, company names/brands replaced by "the Company", files
   shuffled to random IDs C01–C20. A fresh AI agent (Claude Sonnet) reads each file with only trend metrics —
   never the M/Z scores, the name, or the role. Every quote is checked **word-for-word** by Python (invented or
   edited quotes are dropped; 0 in the final run). Prompt: [`prompts/forensic_v1.md`](prompts/forensic_v1.md).
   An independent code review caught that 3 filings' MD&A had been cut from a cross-reference instead of the real
   heading; this was fixed, and those AI readings were re-run before the results above.

### Rules fixed before results
Formulas flag = M-Score > −1.78 OR Z-Score < 1.81 · AI flag = score ≥ 7 · Combined OR = formula flag OR AI ≥ 7 ·
Combined AND = formula flag AND AI ≥ 5.

## Limitations
- Small sample (10 + 10): counts, not statistical proof.
- Only SEC-charged frauds with XBRL data (test years 2014–2016): survivorship and selection bias.
- The AI may still recognise companies from products or context, even with names removed.
- M-Score was fit on 1980s data; Z-Score was designed for manufacturers; neutral soft components weaken M-Score for
  service firms.
- Z-Score market value uses the public float on the 10-K cover.
- Peer "no SEC action found" checks were web searches of sec.gov, not an exhaustive database.

## What changed vs the source idea
Inspired by an Instagram guide ("3 AI finance projects"). Changes: Python does all math (the AI never computes
ratios); numbers as originally reported; blind anonymised AI input; quotes verified; no "fraud" verdicts or
short-selling calls; Wirecard dropped (it never filed a US 10-K); results reported honestly instead of
pre-written resume numbers.

## Run it yourself
```powershell
py -3 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
$env:SEC_USER_AGENT = "your-project your@email"   # required by the SEC
$env:PYTHONPATH = "src"
.venv\Scripts\python scripts\build_data.py         # SEC data -> data/processed/panel.csv
.venv\Scripts\python scripts\prepare_ai_inputs.py  # blind MD&A inputs (needs prompts/forensic_v1.md)
# run an AI agent on each data/ai_inputs/Cxx.md -> data/ai/raw/Cxx.json
.venv\Scripts\python scripts\validate_ai.py        # quote check -> results/ai_scores.json
.venv\Scripts\python scripts\evaluate.py           # results/summary.json
.venv\Scripts\python -m streamlit run app/Home.py
.venv\Scripts\python -m pytest
```

## Resume line (numbers from this repo's own run)
*Built an AI-assisted forensic accounting screen in Python: computed Beneish M-Score and Altman Z-Score from
as-originally-reported SEC XBRL data and added a blind, quote-verified AI review of MD&A text. On 10 SEC-charged
fraud companies vs 10 matched peers, with rules fixed in advance, the formulas flagged 5 of 10 frauds vs 2 of 9
peers.*

---
Research and education project. **Not investment advice.** A flag is a warning sign, never proof of fraud.
