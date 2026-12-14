"""Method page: plain-English explanation of every step."""
import streamlit as st
from style import apply_style, footer, html, page_header

LINKS = [("Code on GitHub", "https://github.com/Aiz-commits/ai-forensic-red-flag-detector"),
         ("LinkedIn", "https://www.linkedin.com/in/ilyass-aizzi")]

st.set_page_config(page_title="Method", page_icon="🔎", layout="wide")
apply_style("Fraud Red-Flag Detector", "A student research project · 2026")
page_header("How it works", "Every step in plain English: the companies, the year tested, the formulas, the AI and the rules.")
st.markdown("""
### 1. The companies
- **10 companies the SEC charged** over their financial reporting (fraud years 2013–2018), each with an SEC source.
- **10 honest peers**: same industry code, closest size in the same year, no SEC accounting action found.
- Banks and insurers are excluded (the formulas don't fit them).

### 2. Which year is tested
The **last annual report filed before the first public warning sign** — the first SEC filing that says earlier
reports can't be relied on (8-K Item 4.02), or a late-filing notice where the report then really came late.
That year must be inside the fraud years. Peers use the same year.

### 3. Numbers as investors saw them
All numbers come from the SEC's free XBRL data, taken from the **first** 10-K filed for that year — not
later corrected (restated) numbers. Both this year and last year come from that same report.

### 4. Two classic formulas (all math in Python)
- **Beneish M-Score** (1999): 8 ratios about receivables, margins, asset quality, growth, depreciation,
  overhead, leverage and accruals. **Above −1.78 = flag.** If a company never reports a line
  (e.g. truckers have no "cost of goods sold"), that part is set to neutral (1.0) and shown on its page.
- **Altman Z-Score** (1968): 5 ratios about liquidity, retained profit, operating profit, market value and
  sales. **Below 1.81 = distress flag.**

### 5. Blind AI reading
- The management discussion (MD&A) is cut out of each report, the **company name and brands are replaced by
  "the Company"**, and files get random IDs (C01–C20).
- A fresh AI agent reads each file alone, with only simple trend metrics — **never the M-Score or Z-Score, the
  name, or whether it is a fraud case** — and lists places where management's words don't fit the numbers.
- **Every quote is checked word-for-word by Python**; invented quotes are removed.
- Prompt version `forensic_v1`. Compared with the Instagram guide that inspired the project, it removes AI math,
  "fraud" verdicts and short-selling calls, and adds blind input and quote checks.

### 6. Rules fixed before results
Formulas flag = M-Score flag OR Z distress · AI flag = score ≥ 7 · Combined OR = formula flag OR AI ≥ 7 ·
Combined AND = formula flag AND AI ≥ 5.
""")
st.info("Research and education project. Not investment advice.")
html(footer(LINKS, "A student learning project by Ilyass Aizzi — a flag is a warning sign, never proof of fraud."))
