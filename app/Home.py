"""AI Forensic Red-Flag Detector — overview page."""
import plotly.graph_objects as go
import streamlit as st

from data import load_cases, load_evaluation, load_panel, load_summary
from hidden_names import hidden_labels
from style import BLUE, apply_style, card, footer, hero, html, stat

LINKS = [("Code on GitHub", "https://github.com/Aiz-commits/ai-forensic-red-flag-detector"),
         ("My other project: Earnings Call Tone", "https://earnings-call-tone.streamlit.app"),
         ("LinkedIn", "https://www.linkedin.com/in/ilyass-aizzi")]

st.set_page_config(page_title="AI Forensic Red-Flag Detector", page_icon="🔎", layout="wide")
apply_style("Fraud Red-Flag Detector", "A student research project · 2026")
FRAUD, PEER = "#eb6834", BLUE

html(hero("The problem: accounting fraud",
          "Some companies ", "lie", " about how much money they make.",
          "People trust the yearly report and invest. When the truth comes out, they can lose their savings, "
          "and workers can lose their jobs."))
problem = [("👥", "Who has the problem", "Anyone who trusts a company's report: savers, investors and workers."),
           ("⚠️", "What goes wrong", "The report shows profit that is not real, and people find out too late, from the news."),
           ("🔎", "Why it matters", "Warning signs can already be in the report. Seen early, they are a reason to look closer.")]
for col, (icon, title, body) in zip(st.columns(3), problem):
    with col:
        html(card(title, body, icon))

st.subheader("What I built: a tool that looks for red flags")
st.markdown("Can simple tools spot warning signs **before** the news does? I tested mine on 10 companies later charged "
            "with accounting fraud by the SEC (the US market regulator) and 10 similar honest ones. It only saw the "
            "last yearly report from before the first public warning. Company names are hidden.")

summary = load_summary()
ev = load_evaluation()
mean_f = ev[ev.role == "fraud"].ai_score.mean()
mean_p = ev[ev.role == "peer"].ai_score.mean()
fo = summary["formulas"]
stats = [(str(len(ev)), "companies: 10 SEC-charged frauds + 10 honest look-alikes"),
         (f"{fo['frauds_flagged']} of {fo['frauds_total']}", "fraud companies flagged by the two formulas"),
         (f"{fo['peers_flagged']} of {fo['peers_total']}", "honest companies wrongly flagged (1 had no score)"),
         (f"{mean_f:.1f} vs {mean_p:.1f}", "average AI risk score, fraud vs honest (exploratory)")]
for col, (value, label) in zip(st.columns(4), stats):
    with col:
        html(stat(value, label))

st.subheader("How it works")
steps = [("📑", "1 · Numbers", "Two classic formulas use the reported accounts: Beneish M-Score (signs of "
                              "earnings manipulation) and Altman Z-Score (financial distress)."),
         ("🤖", "2 · Words", "An AI reads management's own discussion with the company name removed, gives a "
                            "risk score, and quotes its evidence. Python checks every quote word for word."),
         ("📏", "3 · Rules first", "The flag lines were fixed before looking at any result, then the same rules "
                                  "were applied to every company.")]
for col, (icon, title, body) in zip(st.columns(3), steps):
    with col:
        html(card(title, body, icon))

names = {"formulas": "Formulas only (M-Score or Z-Score flag)", "ai": "AI only (risk score ≥ 7)",
         "combined_or": "Either flags (formula OR AI ≥ 7)", "combined_and": "Both flag (formula AND AI ≥ 5)"}
rows = [{"Detector": names[k], "Fraud companies flagged": f"{v['frauds_flagged']} of {v['frauds_total']}",
         "Honest companies flagged": f"{v['peers_flagged']} of {v['peers_total']}",
         "Not computable": v["not_computable"]} for k, v in summary.items()]
st.subheader("Results (rules fixed before looking at results)")
st.dataframe(rows, hide_index=True, width="stretch")

st.caption(f"Exploratory, not a pre-set rule: average AI risk score {mean_f:.1f} for fraud companies vs "
           f"{mean_p:.1f} for honest companies (scale 1–10).")

st.subheader("M-Score in the test year")
labels = hidden_labels(load_cases())
panel = load_panel()
tests = panel[panel.is_test_year == True].dropna(subset=["m_score"])  # noqa: E712
fig = go.Figure()
for role, color, label in [("fraud", FRAUD, "SEC-charged fraud"), ("peer", PEER, "Honest peer")]:
    d = tests[tests.role == role]
    fig.add_trace(go.Scatter(
        x=d.m_score, y=[label] * len(d), mode="markers", name=label, text=d.ticker.map(labels),
        marker=dict(size=13, color=color, line=dict(width=2, color="#FFFFFF")),
        hovertemplate="<b>%{text}</b><br>M-Score %{x:.2f}<extra></extra>"))
fig.add_vline(x=-1.78, line=dict(color="#888", width=1, dash="dot"),
              annotation_text="flag line −1.78 · right of it = flagged", annotation_position="bottom right",
              annotation_font_color="#555")
fig.update_yaxes(range=[-0.6, 1.6])
fig.update_layout(height=300, plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", margin=dict(l=10, r=10, t=30, b=10),
                  xaxis=dict(title="Beneish M-Score", gridcolor="#eee", zeroline=False),
                  yaxis=dict(showgrid=False, automargin=True), legend=dict(orientation="h", y=1.15))
st.plotly_chart(fig, width="stretch")
st.caption("One company has no M-Score: an early-stage biotech with almost no revenue.")

st.subheader("Limitations — read before quoting any number")
st.markdown("""
- **Small sample:** 10 fraud companies and 10 peers. Results are counts, not statistical proof.
- **Survivorship and selection:** only frauds the SEC charged and that filed machine-readable (XBRL) reports; test years 2014–2016.
- **The AI may still recognise famous companies** from product or brand details, even with names removed.
- **M-Score was built on 1980s data**; Z-Score was designed for manufacturers. Some Beneish parts are set to
  neutral when a company never reports that line (shown per company).
- **Market value** in the Z-Score uses the public float reported in the 10-K.
""")
st.info("Research and education project. Not investment advice, and a flag is a warning sign — never proof of fraud.")
html(footer(LINKS, "Built by Ilyass Aizzi, business student at Al Akhawayn University. "
                   "A student learning project — a flag is a warning sign, never proof of fraud."))
