# AI Forensic Red-Flag Detector — Design

Date: 2026-11-30 · Status: draft for approval

## 1. Intent and why

A public portfolio project for a BBA student (Data Analytics & AI + FinTech) aiming at
finance/audit/risk internships (Big 4, bank risk teams) and a US STEM MSc.

It answers one question honestly: **"Do classic accounting formulas plus an AI reading of
management's words flag companies that the SEC later charged with accounting fraud, more
often than similar honest companies?"**

It continues the student's existing story ("I build AI tools that read financial documents and
catch problems", after the Excelium audit app). Success = a recruiter or professor can open
the page, understand the result in 1 minute, and the student can defend every number in an
interview.

Origin: idea #3 from an Instagram guide (@nishantaqc). We keep the idea, fix its weak points
(AI doing math, fake resume numbers, Wirecard has no 10-K).

## 2. Goals

1. Pull free SEC data and compute **Beneish M-Score** (8 components) and **Altman Z-Score** per
   company-year, using numbers **as originally reported** (what investors saw at the time,
   not later restated values).
2. Build a test set: ~10 companies the SEC charged with accounting fraud (manipulated years
   2010–2020) + ~10 matched honest peers (same industry, similar size, no SEC accounting action).
3. AI reads the MD&A section and compares words vs numbers, outputting structured "gap" flags
   with **verbatim quotes that Python verifies exist in the filing**.
4. Honest evaluation table: for formulas alone, AI alone, and combined — how many frauds were
   flagged (catch rate) and how many honest peers were wrongly flagged (false alarms), measured
   on the last fiscal year **before** the fraud became public.
5. A clean Streamlit page + public GitHub repo + one-page README summary.

## 3. Non-goals

- The earnings-call analyzer and portfolio rebalancer (separate later projects).
- Real-time screening of the whole market.
- Predicting stock returns or producing trade ideas.

## 4. Anti-goals (failure even if it "works")

- Any made-up number, or resume claims not produced by this project's own run.
- Saying "detects fraud". Wording is always "flags warning signs" / "risk score".
- Anything that reads as investment advice ("short this", "buy/sell").
- The AI computing ratios or scores — all math is Python. AI only reads text and explains.
- Leaking the student's email/contact (SEC requires a contact in the User-Agent; it comes from
  an environment variable, never committed).
- Paid tools or APIs.

## 5. Constraints

- Free only. Windows 11, Python via `py -3`, project venv. ~3 GB free RAM typical.
- SEC structured data (XBRL "companyfacts" API) is reliable only from ~2009–2011 onward, so the
  fraud set uses cases with manipulated fiscal years ≥ 2010. Older famous frauds (Enron,
  WorldCom) are out of the main test; may appear later as a hand-entered bonus.
- SEC fair-access rules: identify via User-Agent, stay under 10 requests/second; cache every
  download to disk so each file is fetched once.
- Explanations and UI in simple English.

## 6. Approaches considered (AI layer)

| | How | Trade-off |
|---|---|---|
| A. Pre-computed | Claude Code reads each MD&A once with a fixed prompt; results saved as JSON in the repo; the page only displays them | Free, reproducible, demo can't break; visitors can't try new companies |
| B. Live | Page calls Gemini free tier on demand | "Try any ticker" wow factor; free-tier limits, slower, needs key |
| **C. Both (chosen by the student)** | A for the 20 test companies first; B added later as a "try your own company" tab | A is built and evaluated first; B is a later phase and never feeds the evaluation table |

## 7. The design

### 7.1 Data
- **Numbers:** SEC `companyfacts` JSON per company (cached in `data/raw/`). For each fiscal year,
  pick the value from the **first 10-K filed for that year** (earliest `filed` date with
  `form == "10-K"`), not later restatements. This avoids hindsight.
- **Text:** the MD&A section (Item 7) of those same original 10-Ks, extracted from the filing
  HTML in EDGAR and saved as plain text in `data/text/`.
- **Case list:** stored in `data/cases.csv` with: ticker, CIK, role (fraud/peer), matched pair id,
  manipulated years, public-disclosure date, source URL (SEC press release or litigation release).
  Verified fraud candidates so far (SEC releases): Kraft Heinz (2021-174), MiMedx (2019-243),
  Super Micro Computer (2020-190), Synchronoss (2022-101). Builder verifies ~6 more from SEC
  press/litigation releases using the same rule (SEC charged the company over financial
  reporting, manipulated years ≥ 2010, company filed 10-Ks).
- **Peers:** same SIC code (from EDGAR submissions API), closest total assets in the test year,
  no SEC accounting enforcement found.

### 7.2 Numbers engine (Python)
- Beneish 8 components (DSRI, GMI, AQI, SGI, DEPI, SGAI, LVGI, TATA) and M-Score; flag at
  M > −1.78 (standard cutoff).
- Altman Z-Score (original public-company version); flag "distress" at Z < 1.81. Note in the
  UI that Z was designed for manufacturers.
- Extra trend metrics shown (not scored): DSO, cash conversion (CFO / net income), accruals ratio.
- Missing XBRL tags: a small mapping of alternative tag names per item; if still missing, the
  score is "not computable" and shown as such (never filled with guesses).
- Unit-tested with hand-calculated examples.

### 7.3 AI text engine (pre-computed)
- Input per company-year: the Python-computed metric panel + MD&A text with the company
  name/ticker replaced by "the Company" (reduces the AI recognising famous cases).
- Prompt: the improved version of the guide's forensic prompt, saved in `prompts/forensic_v1.md`.
  Output JSON: list of gaps (metric_trend, management_quote, severity 1–10, pattern label,
  diligence step) + `text_risk_score` 1–10 + short summary. "10" means "very high risk", not
  "fraud".
- Python validation: every quote must appear verbatim in the MD&A text, otherwise the gap is
  dropped and logged. Results saved to `data/ai/<ticker>_<year>.json` with the prompt version.
- Run by Claude Code in this workspace (no API cost).

### 7.4 Evaluation
- Test year per company = last fiscal year whose 10-K was filed before the public disclosure
  date (peers use the same year as their pair).
- Three detectors: formulas (M-Score flag OR Z distress), AI (text_risk_score ≥ 7), combined
  (both formula flag and AI ≥ 5 — exact rule fixed before looking at results and written in the README).
- Table: catch rate, false-alarm rate, per company row. Small sample → shown as counts
  ("6 of 10"), no claims of statistical significance.
- Limitations section: small sample, survivorship, AI may still know famous cases, M-Score built
  on 1980s data.

### 7.5 Page (Streamlit)
- **Overview:** the question, the results table, one chart (M-Score of fraud vs peers), the
  honest limitations.
- **Company view:** pick a company → 5-year metric trends, scores, AI gaps with quotes and links
  to the original filing.
- **Method:** plain-English explanation of both formulas and the AI step.
- **Try your own (Phase 2):** type a ticker → live pull + Gemini free analysis, clearly labelled
  "not part of the evaluation"; falls back to formulas-only without a key.

### 7.6 Repo
`C:\Users\newga\projects\forensic-detector`, public GitHub repo later (student approves the
push). Python venv, `requirements.txt`, pytest, README with the one-page summary and a resume
bullet filled with the real results only.

## 8. Phasing (what matters most first)

1. Case list verified + data pull + numbers engine with tests.
2. Evaluation of formulas alone (first real result).
3. AI text engine for the 20 companies + combined evaluation.
4. Streamlit page (Overview, Company, Method) + README.
5. Later: live "try your own" tab, deploy to Streamlit Cloud, LinkedIn post, Wirecard bonus.

## 8b. Decisions after builder check (designer's calls, overriding earlier text where they differ)

1. **Public-disclosure date** = the EARLIEST public sign of trouble: company announcement of a
   restatement / internal investigation / SEC inquiry, or a widely reported short-seller report,
   or the SEC charge — whichever came first. Stored in `cases.csv` with its source URL.
   (Kraft Heinz: Feb 2019 announcement, not the 2021 SEC release.)
2. **Test year** = last fiscal year whose 10-K was filed before that date AND that is inside the
   manipulated years. If no such year exists, the case is excluded and the reason logged.
3. **Eligible companies:** non-financial only (exclude SIC 6000–6799: banks, insurers, REITs,
   etc.), filed 10-K (not 20-F/40-F), XBRL data available for test year and the year before.
4. **AI does not see M-Score or Z-Score.** It gets raw trend metrics only (revenue growth, gross
   margin, DSO, DIO, cash conversion, accruals ratio, SG&A % revenue) + MD&A text. This keeps
   "formulas" and "AI" independent so the comparison is fair.
5. **Combined detector:** both rules are pre-registered in the README before results exist and
   both are reported: **OR** (formula flag OR AI ≥ 7, catch-focused) and **AND** (formula flag
   AND AI ≥ 5, fewer false alarms).
6. **AI scope:** test year only (≈20 runs). Company view shows 5-year formula trends, and AI gaps
   for the test year only.
7. **"As originally reported" for t−1:** both year t and year t−1 values come from the SAME
   original 10-K for year t (current + comparative column = what investors saw at that time).
   Facts are keyed on period `end` date + `form == "10-K"` + the accession of that first filing,
   NOT on the companyfacts `fy` field (which is the filing's fiscal year).
8. **Source prompt:** the guide's prompt is kept privately in `prompts/_source_guide.md`
   (git-ignored, not republished); the public `prompts/forensic_v1.md` is our rewrite, and the
   README lists what changed (no math by AI, verified quotes, no "fraud" verdict, no trade call).

## 9. Left to the builder

Exact XBRL tag mapping, MD&A extraction method, library choices beyond pandas/requests/streamlit,
chart styling (clean, minimal), file layout inside `src/`, test structure.
