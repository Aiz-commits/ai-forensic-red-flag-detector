# AI Forensic Red-Flag Detector Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Test whether Beneish/Altman formulas plus an AI reading of MD&A text flag SEC-charged accounting-fraud companies more often than matched honest peers, and show the honest result on a Streamlit page.

**Architecture:** A cached SEC client pulls `companyfacts` JSON and 10-K HTML. Python extracts as-originally-reported statements, computes scores, and evaluates fixed detectors. MD&A text is anonymised into blind input files that fresh AI agents analyse; Python validates their JSON (verbatim quotes) before evaluation. Streamlit only reads result files.

**Tech Stack:** Python 3.12+ (`py -3`), venv, requests, pandas, beautifulsoup4 + lxml, streamlit, plotly, pytest.

**Spec:** `docs/superpowers/specs/2026-11-30-forensic-detector-design.md` (section 8b overrides earlier text).

## Global Constraints

- Project root: `C:\Users\newga\projects\forensic-detector`. All commands run from it, using `.venv\Scripts\python`.
- Free only: no paid API, no API key needed for phases 1–4.
- SEC requests send `User-Agent` from env var `SEC_USER_AGENT`; missing → raise `RuntimeError("Set SEC_USER_AGENT ...")`. Never hard-code or commit a contact. Max 10 req/s (use ≥0.15 s between requests). Every download cached in `data/raw/`.
- AI never computes ratios or scores; Python does all math.
- Missing required data → value `None` / "not computable", never guessed. Only `securities` and `long_term_debt` default to 0 when their tags are absent (documented in README).
- Wording everywhere: "warning signs" / "risk score". Never "detects fraud", never buy/sell/short language.
- Thresholds (fixed now, before results): M-Score flag `m > -1.78`; Altman distress `z < 1.81`; AI flag `text_risk_score >= 7`; combined OR = `formula_flag or ai >= 7`; combined AND = `formula_flag and ai >= 5`.
- Fiscal year label = calendar year of the period end date. Facts keyed on period `end` + `form == "10-K"` + accession of the first 10-K for that period; never on companyfacts `fy`.
- Non-financial companies only (SIC not in 6000–6799), 10-K filers only.
- Commits end with: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. A company that never tags COGS or SG&A (common for software firms) → its M-Score shows "not computable", the app doesn't crash and doesn't show 0. (Task 3 `test_missing_sga_gives_none`)
2. A period restated in a later 10-K → the ORIGINAL filing's value is used. (Task 2 `test_uses_first_filing_not_restatement`)
3. A non-December fiscal year (Super Micro ends in June) → right period picked, labelled by period-end year. (Task 2 `test_june_fiscal_year`)
4. 10-K HTML whose table of contents also says "Item 7" → the real MD&A section is extracted, not the TOC line. (Task 7 `test_skips_table_of_contents`)
5. AI quote with curly quotes / extra spaces → still matches; an invented quote is dropped and logged. (Task 8 `test_quote_normalisation` and `test_fabricated_quote_dropped`)

---

### Task 1: Project scaffold + cached SEC client

**Files:**
- Create: `requirements.txt`, `pytest.ini`, `.gitignore`, `src/forensic/__init__.py`, `src/forensic/sec_client.py`
- Test: `tests/test_sec_client.py`

**Interfaces:**
- Produces: `class SecClient(user_agent: str, cache_dir: Path, min_interval: float = 0.15)` with `get_json(url: str) -> dict`, `get_text(url: str) -> str`; `SecClient.from_env(cache_dir: Path = Path("data/raw")) -> SecClient`.

- [ ] **Step 1: Scaffold.** `git init`; `py -3 -m venv .venv`; `requirements.txt` = requests, pandas, beautifulsoup4, lxml, streamlit, plotly, pytest. `pytest.ini`: `pythonpath = src`, `testpaths = tests`. `.gitignore`: `.venv/`, `data/raw/`, `prompts/_source_guide.md`, `.env`, `__pycache__/`. Install: `.venv\Scripts\python -m pip install -r requirements.txt`.
- [ ] **Step 2: Write failing tests** in `tests/test_sec_client.py`:
  - `test_from_env_requires_user_agent` (monkeypatch delenv → `pytest.raises(RuntimeError)`).
  - `test_second_call_uses_cache`: monkeypatch `requests.Session.get` with a counter returning a fake response `{"a": 1}`; two `get_json` calls on the same URL → result `{"a": 1}` both times, counter `== 1`, a file exists in `tmp_path`.
  - `test_sends_user_agent`: fake get captures headers → `headers["User-Agent"] == "test-agent"`.
- [ ] **Step 3: Run** `.venv\Scripts\python -m pytest tests/test_sec_client.py -v` → FAIL (module missing).
- [ ] **Step 4: Implement** `SecClient`. Cache file name = sha256 of URL + `.json`/`.txt`; sleep so consecutive network calls are ≥ `min_interval` apart; `raise_for_status()`.
- [ ] **Step 5: Run tests** → PASS.
- [ ] **Step 6: Copy the guide prompt privately.** Save the reel guide's forensic prompt text to `prompts/_source_guide.md` (git-ignored) with its source URL `https://docs.google.com/document/d/1ks5XG3TdyYanTVFiO2ufysAb80j3VFrgw8HDLJGRVc4`.
- [ ] **Step 7: Commit** `feat: scaffold project and cached SEC client`.

### Task 2: As-originally-reported statement extraction

**Files:**
- Create: `src/forensic/facts.py`
- Test: `tests/test_facts.py` (small hand-made companyfacts dicts built inside the test file)

**Interfaces:**
- Consumes: companyfacts dict (SEC format: `facts[taxonomy][tag]["units"]["USD"]` list of `{end, start?, val, accn, form, filed, fp, fy}`).
- Produces:
  - `@dataclass Statement`: `revenue, cogs, sga, depreciation, net_income, cfo, receivables, inventory, current_assets, ppe_net, securities, total_assets, current_liabilities, long_term_debt, total_liabilities, retained_earnings, ebit, market_value_equity` — all `float | None`.
  - `@dataclass FilingRef`: `accession: str, filed: date, period_end: date`; property `fiscal_year -> int` (= `period_end.year`).
  - `list_original_10ks(companyfacts: dict) -> dict[int, FilingRef]` — per fiscal year, the earliest-filed 10-K whose `Assets` fact has `end == period_end`.
  - `extract_pair(companyfacts: dict, filing: FilingRef) -> tuple[Statement, Statement]` — (current, prior) both from that one accession.

- [ ] **Step 1: Write failing tests:**
  - `test_uses_first_filing_not_restatement`: two 10-K accessions both report Revenues for period ending 2016-12-31 (filed 2017-02-20 val 1000; filed 2018-02-20 val 900) → `extract_pair(...)[0].revenue == 1000` for FY2016.
  - `test_june_fiscal_year`: Assets fact `end="2017-06-30"` in a 10-K filed 2017-08-28 → `list_original_10ks(cf)[2017].period_end == date(2017,6,30)`.
  - `test_prior_year_from_same_filing`: same accession has Revenues 2016 (start 2016-01-01) and 2015 (start 2015-01-01) → prior `revenue` is the 2015 value from that accession.
  - `test_tag_fallback`: no `Revenues`, only `RevenueFromContractWithCustomerExcludingAssessedTax` → revenue filled.
  - `test_missing_optional_defaults_zero`: no securities/LTD tags → `securities == 0.0`, `long_term_debt == 0.0`; no SG&A → `sga is None`.
  - `test_ignores_10q`: a 10-Q fact with the same end is not used.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.** Tag fallbacks (first found wins), in `us-gaap` unless noted:
  - revenue: Revenues, RevenueFromContractWithCustomerExcludingAssessedTax, SalesRevenueNet, SalesRevenueGoodsNet
  - cogs: CostOfRevenue, CostOfGoodsAndServicesSold, CostOfGoodsSold · sga: SellingGeneralAndAdministrativeExpense
  - depreciation: DepreciationDepletionAndAmortization, DepreciationAndAmortization, Depreciation
  - net_income: NetIncomeLoss · cfo: NetCashProvidedByUsedInOperatingActivities, NetCashProvidedByUsedInOperatingActivitiesContinuingOperations
  - receivables: AccountsReceivableNetCurrent, ReceivablesNetCurrent · inventory: InventoryNet
  - current_assets: AssetsCurrent · ppe_net: PropertyPlantAndEquipmentNet · total_assets: Assets
  - securities (default 0): MarketableSecuritiesCurrent, AvailableForSaleSecuritiesCurrent, ShortTermInvestments
  - current_liabilities: LiabilitiesCurrent · long_term_debt (default 0): LongTermDebtNoncurrent, LongTermDebt
  - total_liabilities: Liabilities; else `LiabilitiesAndStockholdersEquity − StockholdersEquity`
  - retained_earnings: RetainedEarningsAccumulatedDeficit · ebit: OperatingIncomeLoss
  - market_value_equity: `dei:EntityPublicFloat` from the same accession (any end date)
  Flow items = facts with `start` and 330–400-day duration; current period ends at `period_end`, prior ends within ±20 days of `period_end − 1 year`. Instant items = no `start`, `end` matching the same two dates.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: extract as-originally-reported statements from companyfacts`.

### Task 3: Scores engine

**Files:**
- Create: `src/forensic/scores.py`
- Test: `tests/test_scores.py`

**Interfaces:**
- Consumes: `Statement` (Task 2).
- Produces: `beneish(cur: Statement, prev: Statement) -> dict` with keys `DSRI, GMI, AQI, SGI, DEPI, SGAI, LVGI, TATA, m_score, m_flag` (values `float|None`, `m_flag: bool|None`); `altman_z(s: Statement) -> dict` with `z_score, z_distress`; `trend_metrics(cur: Statement, prev: Statement) -> dict` with `revenue_growth, gross_margin, gross_margin_prev, dso, dso_prev, dio, cash_conversion, accruals_ratio, sga_pct_revenue`; constants `M_THRESHOLD = -1.78`, `Z_DISTRESS = 1.81`.

- [ ] **Step 1: Write failing tests** with this hand-checked example. prev: sales 1000, cogs 600, receivables 100, current_assets 400, ppe 300, securities 0, total_assets 1000, dep 50, sga 100, current_liab 200, ltd 200, ni 80, cfo 100. cur: sales 1200, cogs 750, receivables 180, current_assets 500, ppe 320, securities 0, total_assets 1200, dep 50, sga 110, current_liab 250, ltd 250, ni 120, cfo 60, retained_earnings 300, ebit 180, market_value_equity 900, total_liabilities 600.
  - `test_beneish_components`: DSRI 1.5, GMI 1.066667, AQI 1.055556, SGI 1.2, DEPI 1.057143, SGAI 0.916667, LVGI 1.041667, TATA 0.05 (`pytest.approx(rel=1e-4)`).
  - `test_m_score`: `m_score ≈ -1.5427`, `m_flag is True`.
  - `test_altman`: `z_score ≈ 2.995`, `z_distress is False`.
  - `test_missing_sga_gives_none`: cur.sga = None → `SGAI is None`, `m_score is None`, `m_flag is None`.
  - `test_zero_division_gives_none`: prev.revenue = 0 → `m_score is None` (no exception).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.** Standard Beneish 8-variable model: `M = -4.84 + 0.920·DSRI + 0.528·GMI + 0.404·AQI + 0.892·SGI + 0.115·DEPI − 0.172·SGAI + 4.679·TATA − 0.327·LVGI` (AQI uses `1 − (CA+PPE+securities)/TA`; DEPI = dep rate prev / dep rate cur with rate `dep/(dep+ppe)`; LVGI uses `(CL+LTD)/TA`; TATA `(NI−CFO)/TA`). Altman `Z = 1.2·WC/TA + 1.4·RE/TA + 3.3·EBIT/TA + 0.6·MVE/TL + 1.0·Sales/TA`. Any None or zero denominator → that component None → score None.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: Beneish M-Score, Altman Z-Score and trend metrics`.

### Task 4: Verified case list

**Files:**
- Create: `data/cases.csv`, `src/forensic/cases.py`
- Test: `tests/test_cases.py`

**Interfaces:**
- Produces: `@dataclass Case`: `ticker: str, cik: int, name: str, sic: int, role: Literal["fraud","peer"], pair_id: int, manipulated_years: tuple[int,int], disclosure_date: date, source_url: str, notes: str`; `load_cases(path: Path = Path("data/cases.csv")) -> list[Case]`. CSV columns in that order; `manipulated_years` written `2015-2017`; peers copy their pair's `manipulated_years` and `disclosure_date`.

- [ ] **Step 1: Write failing tests** on the real file: `test_ten_pairs` (10 fraud + 10 peer, each `pair_id` has exactly one of each); `test_no_financials` (no `sic` in 6000–6799); `test_fraud_sources_are_sec` (every fraud `source_url` contains `sec.gov`); `test_peers_same_sic_2digit` (peer `sic // 100 == fraud sic // 100`); `test_years_in_range` (`manipulated_years[0] >= 2010`).
- [ ] **Step 2: Implement `load_cases`.** Run → tests fail on the missing CSV.
- [ ] **Step 3: Research frauds.** Start with the verified 4: Kraft Heinz (SEC 2021-174; disclosure = Feb 2019 company announcement), MiMedx (2019-243), Super Micro Computer (2020-190), Synchronoss (2022-101). Add 6 more from sec.gov press/litigation releases meeting: SEC charged the company over financial reporting, manipulated years ≥ 2010, 10-K filer, non-financial, XBRL `companyfacts` exists (fetch it via `SecClient`). Candidates to check: Under Armour, Hertz, Celadon, Comscore, Marvell, Weatherford, Iconix, Roadrunner, Tangoe, Osiris, Diamond Foods. For each, `disclosure_date` = earliest public sign (company restatement/investigation announcement, short report, or SEC charge) with that source noted in `notes`. CIK and SIC from `https://data.sec.gov/submissions/CIK##########.json`.
- [ ] **Step 4: Pick peers.** Same SIC (fall back to same 2-digit SIC), closest `Assets` in the fraud's test year, search sec.gov for "<name> SEC charges accounting" to confirm no accounting enforcement; note the check in `notes`.
- [ ] **Step 5: Run** → PASS.
- [ ] **Step 6: Commit** `data: verified fraud cases and matched peers`.

### Task 5: Panel builder

**Files:**
- Create: `src/forensic/pipeline.py`, `scripts/build_data.py`
- Test: `tests/test_pipeline.py`

**Interfaces:**
- Consumes: `SecClient`, `list_original_10ks`, `extract_pair`, `beneish`, `altman_z`, `trend_metrics`, `load_cases`.
- Produces: `test_year(case: Case, filings: dict[int, FilingRef]) -> int | None` — latest fiscal year with `filed < disclosure_date` and inside `manipulated_years`; peers use their pair fraud's test year (passed in). `build_panel(cases: list[Case], client: SecClient) -> pd.DataFrame` with one row per company × fiscal year (test year and up to 4 years before): `ticker, role, pair_id, fiscal_year, is_test_year, accession, filed`, all score + trend keys. Script writes `data/processed/panel.csv` and `data/processed/excluded.csv` (`ticker, reason`).

- [ ] **Step 1: Write failing tests** for `test_year`: filings FY2015 (filed 2016-03-01), FY2016 (2017-03-01), FY2017 (2018-03-01); disclosure 2017-11-01, manipulated 2014–2017 → `2016`. Disclosure 2016-01-01 with manipulated 2016–2017 → `None`.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** Excluded cases (no test year, no companyfacts) go to `excluded.csv`, never silently dropped; a fraud excluded also excludes its peer.
- [ ] **Step 4: Run tests** → PASS. Then run `.venv\Scripts\python scripts/build_data.py` → `panel.csv` exists, every non-excluded case has exactly one `is_test_year` row.
- [ ] **Step 5: Commit** `feat: build 5-year score panel from SEC data` (commit `panel.csv` and `excluded.csv`, not `data/raw/`).

### Task 6: Evaluation (formulas-only first real result)

**Files:**
- Create: `src/forensic/evaluate.py`, `scripts/evaluate.py`
- Test: `tests/test_evaluate.py`

**Interfaces:**
- Consumes: `panel.csv`; optional `ai_scores: dict[str, int]` keyed by ticker.
- Produces: `evaluate(test_rows: pd.DataFrame, ai_scores: dict[str, int] | None = None) -> tuple[pd.DataFrame, dict]` — per-company DataFrame with `formula_flag, ai_flag, combined_or, combined_and` (`bool|None`), and summary dict `{detector: {"frauds_flagged": int, "frauds_total": int, "peers_flagged": int, "peers_total": int, "not_computable": int}}` for detectors `formulas, ai, combined_or, combined_and`. Script writes `results/evaluation.csv` and `results/summary.json`.

- [ ] **Step 1: Write failing tests:** 2 frauds + 2 peers table → `test_formula_flag_or_logic` (m_flag False + z_distress True → `formula_flag True`); `test_counts` (expected counts dict); `test_not_computable_counted` (both scores None → `formula_flag None`, counted in `not_computable`, not in totals); `test_combined_rules` (formula True, ai 5 → `combined_and True`, `combined_or False`; formula False, ai 7 → `combined_or True`); `test_without_ai` (ai detectors all None).
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** using the Global Constraints thresholds.
- [ ] **Step 4: Run** → PASS; then `scripts/evaluate.py` → print the formulas row. **Show this first real result to the user.**
- [ ] **Step 5: Commit** `feat: evaluation of fixed detectors; formulas-only result`.

### Task 7: MD&A extraction + blind AI inputs

**Files:**
- Create: `src/forensic/mdna.py`, `scripts/prepare_ai_inputs.py`
- Test: `tests/test_mdna.py`

**Interfaces:**
- Consumes: `SecClient`, `panel.csv` test-year rows, `load_cases`.
- Produces: `filing_html_url(client: SecClient, cik: int, accession: str) -> str` (primary document from `https://data.sec.gov/submissions/CIK##########.json` `filings.recent` or its `files` pages; URL `https://www.sec.gov/Archives/edgar/data/{cik}/{acc_no_dashes}/{primaryDocument}`); `extract_mdna(html: str) -> str`; `anonymize(text: str, names: list[str]) -> str` (case-insensitive replace of each name/ticker with "the Company"). Script writes `data/text/<ticker>_<year>.txt` (original MD&A), `data/ai_inputs/C01.md … C20.md` (blind), and `data/ai_inputs/_key.csv` (`blind_id, ticker, fiscal_year`; git-ignored until evaluation is done, then committed).

- [ ] **Step 1: Write failing tests:** `test_skips_table_of_contents` (HTML with TOC line "Item 7. Management's Discussion and Analysis ... 25" then the real section of ~600 words ending at "Item 7A" → returns the long section, not the TOC line); `test_stops_at_item_8` (no 7A → ends before "Item 8"); `test_anonymize` ("Acme Corp (ACME) grew" with names ["Acme Corp", "ACME"] → "the Company (the Company) grew").
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** `extract_mdna`: BeautifulSoup text, normalise whitespace, find all "Item 7" heading matches, end each at next "Item 7A" or "Item 8", return the longest candidate; under 500 words → raise `ValueError` (logged in `excluded.csv`, not guessed).
- [ ] **Step 4: Run tests** → PASS. **Step 5: Run the script.** Each blind file = contents of `prompts/forensic_v1.md` (Task 8 Step 1 — write it before running this script) + trend metrics table (from `trend_metrics` only — **no M-Score, no Z-Score, no name, no role**) + anonymised MD&A. Blind ids assigned in shuffled order (fixed seed 42).
- [ ] **Step 6: Commit** `feat: MD&A extraction and blind AI inputs` (add `data/ai_inputs/_key.csv` to `.gitignore` now).

### Task 8: AI prompt, blind runs, validation

**Files:**
- Create: `prompts/forensic_v1.md`, `src/forensic/ai_check.py`, `scripts/validate_ai.py`
- Test: `tests/test_ai_check.py`

**Interfaces:**
- Consumes: blind inputs, `data/text/*.txt` via `_key.csv`.
- Produces: `normalise(s: str) -> str` (curly→straight quotes, collapse whitespace, lowercase); `validate_ai_output(raw: dict, mdna_text: str) -> tuple[dict, list[str]]` returning cleaned result + log lines; script writes `data/ai/<ticker>_<year>.json` with fields `blind_id, prompt_version: "forensic_v1", gaps[], text_risk_score, summary, dropped[]` and `results/ai_scores.json` (`{ticker: text_risk_score}`), then reruns `scripts/evaluate.py` with AI scores.

- [ ] **Step 1: Write `prompts/forensic_v1.md`** (~1 page): role = forensic accounting analyst; inputs = trend metrics table + MD&A; task = find places where management's words contradict the metric trends; output ONLY JSON: `{"gaps": [{"metric_trend", "management_quote" (exact copy, ≤ 30 words), "severity" 1–10, "pattern" (channel_stuffing | premature_revenue_recognition | capitalized_expenses | related_party_transactions | inventory_obsolescence_hiding | receivables_quality_deterioration | off_balance_sheet_concealment | cookie_jar_reserves | round_tripping | none_yet), "diligence_step"}], "text_risk_score": 1–10, "summary": "≤ 60 words"}`. Rules: do not compute new numbers; quote exactly; legitimate explanations are not gaps; 10 = very high risk of misreporting, not proof; never mention trading. Do not try to identify the company.
- [ ] **Step 2: Write failing tests:** `test_quote_normalisation` (quote with “curly” quotes and double spaces matches straight-quoted text → kept); `test_fabricated_quote_dropped` (quote absent → removed, log line contains it); `test_score_clamped` (`text_risk_score` 12 → 10, 0 → 1); `test_bad_pattern_set_none_yet`; `test_missing_score_raises` (`ValueError`).
- [ ] **Step 3: Run** → FAIL. **Step 4: Implement.** **Step 5: Run** → PASS.
- [ ] **Step 6: Blind runs.** For each `Cxx.md`, dispatch a fresh subagent whose prompt is only: "Read `data/ai_inputs/Cxx.md` and follow it exactly. Write your JSON to `data/ai/raw/Cxx.json`. Do not open any other file in this project." (Never pass `_key.csv` or `cases.csv`.) Run them in batches of 4.
- [ ] **Step 7: Run** `scripts/validate_ai.py` → every company has a JSON or a logged reason; print dropped-quote count. Rerun `scripts/evaluate.py` → all four detector rows filled.
- [ ] **Step 8: Commit** `feat: blind AI MD&A analysis with verified quotes` (now commit `_key.csv` and remove it from `.gitignore`).

### Task 9: Streamlit app

**Files:**
- Create: `app/Home.py`, `app/pages/1_Company.py`, `app/pages/2_Method.py`, `app/data.py`, `.streamlit/config.toml`
- Test: `tests/test_app_data.py`

**Interfaces:**
- Consumes: `results/summary.json`, `results/evaluation.csv`, `data/processed/panel.csv`, `data/ai/*.json`, `data/cases.csv`.
- Produces: `app/data.py` loaders `load_summary() -> dict`, `load_panel() -> pd.DataFrame`, `load_ai(ticker: str, year: int) -> dict | None`, `filing_url(cik: int, accession: str) -> str` (plain functions, testable without Streamlit).

- [ ] **Step 1: Write failing tests** for loaders on the real committed files (summary has the 4 detectors; panel has `is_test_year`; `filing_url(1, "0000001-17-000001")` → `https://www.sec.gov/Archives/edgar/data/1/000000117000001/`).
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement loaders** → PASS.
- [ ] **Step 4: Build pages** (clean light theme, no neon; use `dataviz` skill guidance for the chart):
  - Home: title "AI Forensic Red-Flag Detector", the question in one sentence, results table as counts ("x of y"), one plotly strip chart of test-year M-Score by role with the −1.78 line, "Limitations" box (small sample, survivorship, AI may recognise famous cases, M-Score from 1980s data, public float used as market value), disclaimer "research/education, not investment advice".
  - Company: select box → 5-year lines of M-Score and Z-Score, Beneish component table, AI gaps (quote, severity, pattern, diligence step) for the test year, link to the original filing, SEC source link for frauds.
  - Method: plain-English formulas, thresholds, how blind AI runs and quote checks work, what changed vs the guide's prompt.
- [ ] **Step 5: Verify in the browser pane:** `.venv\Scripts\python -m streamlit run app/Home.py --server.port 8510` (via `.claude/launch.json`), open each page, no errors in the logs, numbers match `summary.json`.
- [ ] **Step 6: Commit** `feat: Streamlit results app`.

### Task 10: README + final check

**Files:**
- Create: `README.md`; Modify: `requirements.txt` (pin versions from `pip freeze` for the listed packages)

- [ ] **Step 1: Write README:** one-page summary (question, data, method, result table copied from `summary.json`, limitations), "Detector rules were fixed before results" section quoting the thresholds, how to reproduce (`SEC_USER_AGENT`, scripts in order), what changed vs the source guide, resume bullet built ONLY from `summary.json` numbers, disclaimer.
- [ ] **Step 2: Verify** full suite `.venv\Scripts\python -m pytest -v` → all PASS; `git status` clean; search committed files for an email address → none.
- [ ] **Step 3: Commit** `docs: README with real results`. Pushing to GitHub waits for the user's OK.
