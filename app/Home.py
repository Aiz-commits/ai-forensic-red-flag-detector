"""AI Forensic Red-Flag Detector — overview page."""
import plotly.graph_objects as go
import streamlit as st

from data import load_evaluation, load_panel, load_summary

st.set_page_config(page_title="AI Forensic Red-Flag Detector", page_icon="🔎", layout="wide")
FRAUD, PEER = "#eb6834", "#2a78d6"  # validated categorical slots 2 and 1

st.title("AI Forensic Red-Flag Detector 🔎")
st.markdown(
    "**The question:** do two classic accounting formulas (Beneish M-Score, Altman Z-Score) and a *blind* AI "
    "reading of management's own words flag companies that the SEC later charged with accounting fraud more "
    "often than similar honest companies? Each company is scored on the **last annual report published before "
    "the first public warning sign**, using numbers **as originally reported**."
)

summary = load_summary()
names = {"formulas": "Formulas only (M-Score or Z-Score flag)", "ai": "AI only (risk score ≥ 7)",
         "combined_or": "Either flags (formula OR AI ≥ 7)", "combined_and": "Both flag (formula AND AI ≥ 5)"}
rows = [{"Detector": names[k], "Fraud companies flagged": f"{v['frauds_flagged']} of {v['frauds_total']}",
         "Honest companies flagged": f"{v['peers_flagged']} of {v['peers_total']}",
         "Not computable": v["not_computable"]} for k, v in summary.items()]
st.subheader("Results (rules fixed before looking at results)")
st.dataframe(rows, hide_index=True, width="stretch")

ev = load_evaluation()
mean_f = ev[ev.role == "fraud"].ai_score.mean()
mean_p = ev[ev.role == "peer"].ai_score.mean()
st.caption(f"Exploratory, not a pre-set rule: average AI risk score {mean_f:.1f} for fraud companies vs "
           f"{mean_p:.1f} for honest companies (scale 1–10).")

st.subheader("M-Score in the test year")
panel = load_panel()
tests = panel[panel.is_test_year == True].dropna(subset=["m_score"])  # noqa: E712
fig = go.Figure()
for role, color, label in [("fraud", FRAUD, "SEC-charged fraud"), ("peer", PEER, "Honest peer")]:
    d = tests[tests.role == role]
    fig.add_trace(go.Scatter(
        x=d.m_score, y=[label] * len(d), mode="markers", name=label, text=d.ticker,
        marker=dict(size=13, color=color, line=dict(width=2, color="#fcfcfb")),
        hovertemplate="<b>%{text}</b><br>M-Score %{x:.2f}<extra></extra>"))
fig.add_vline(x=-1.78, line=dict(color="#888", width=1, dash="dot"),
              annotation_text="flag line −1.78 · right of it = flagged", annotation_position="bottom right",
              annotation_font_color="#555")
fig.update_yaxes(range=[-0.6, 1.6])
fig.update_layout(height=300, plot_bgcolor="#fcfcfb", paper_bgcolor="#fcfcfb", margin=dict(l=10, r=10, t=30, b=10),
                  xaxis=dict(title="Beneish M-Score", gridcolor="#eee", zeroline=False),
                  yaxis=dict(showgrid=False), legend=dict(orientation="h", y=1.15))
st.plotly_chart(fig, width="stretch")
st.caption("One company (LADX) has no M-Score: an early-stage biotech with almost no revenue.")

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
