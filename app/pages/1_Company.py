"""Company view: 5-year score trends, Beneish components, AI gaps with verified quotes."""
import plotly.graph_objects as go
import streamlit as st

from style import apply_style, footer, html
from data import company_choices, load_ai, load_cases, load_evaluation, load_panel
from hidden_names import hidden_labels, hide_names

LINKS = [("Code on GitHub", "https://github.com/Aiz-commits/ai-forensic-red-flag-detector"),
         ("LinkedIn", "https://www.linkedin.com/in/ilyass-aizzi")]

st.set_page_config(page_title="Company view", page_icon="🔎", layout="wide")
apply_style("Fraud Red-Flag Detector", "A student research project · 2026")
cases, panel, ev = load_cases(), load_panel(), load_evaluation()
choosable = set(company_choices(cases, panel, ev))
label = {t: text for t, text in hidden_labels(cases).items() if t in choosable}
chosen = st.selectbox("Company", list(label.values()))
ticker = next(t for t, text in label.items() if text == chosen)
rows = panel[panel.ticker == ticker].sort_values("fiscal_year")
test = rows[rows.is_test_year == True].iloc[0]  # noqa: E712
e = ev.set_index("ticker").loc[ticker]

st.title(chosen)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Test year", int(test.fiscal_year))
c2.metric("M-Score", "n/a" if test.m_score != test.m_score else f"{test.m_score:.2f}")
c3.metric("Z-Score", "n/a" if test.z_score != test.z_score else f"{test.z_score:.2f}")
c4.metric("AI risk score", f"{int(e.ai_score)} / 10" if e.ai_score == e.ai_score else "n/a")
st.caption("A real company with its name hidden: this project is about the warning signs, not about blaming anyone. "
           "The test year is the last annual report filed before the first public warning sign.")


def trend(col, line, title):
    fig = go.Figure(go.Scatter(x=rows.fiscal_year, y=rows[col], mode="lines+markers",
                               line=dict(width=2, color="#2a78d6"), marker=dict(size=9),
                               hovertemplate="%{x}: %{y:.2f}<extra></extra>"))
    fig.add_hline(y=line, line=dict(color="#888", width=1, dash="dot"))
    fig.update_layout(title=title, height=260, margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor="#fcfcfb",
                      paper_bgcolor="#fcfcfb", xaxis=dict(dtick=1, gridcolor="#eee"), yaxis=dict(gridcolor="#eee"))
    return fig


left, right = st.columns(2)
left.plotly_chart(trend("m_score", -1.78, "M-Score by year (above dotted line = flag)"), width="stretch")
right.plotly_chart(trend("z_score", 1.81, "Z-Score by year (below dotted line = distress)"), width="stretch")

st.subheader("Beneish components in the test year")
comps = ["DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "LVGI", "TATA"]
st.dataframe([{c: None if test[c] != test[c] else round(test[c], 3) for c in comps}], hide_index=True)
if isinstance(test.get("neutralised"), str) and test.neutralised:
    st.caption(f"Set to neutral (1.0) because the company does not report that line: {test.neutralised}")

st.subheader("AI reading of management's discussion (blind, name removed)")
ai = load_ai(ticker, int(test.fiscal_year))
if ai is None:
    st.write("No AI result for this company.")
else:
    st.write(hide_names(ai["summary"]))
    for g in ai["gaps"]:
        with st.container(border=True):
            st.markdown(f"**{hide_names(g['metric_trend'])}** · severity {g['severity']}/10 · pattern: `{g['pattern']}`")
            st.markdown(f"> “{hide_names(g['management_quote'])}”")
            st.caption(f"Next check: {hide_names(g['diligence_step'])}")
    if ai.get("dropped"):
        st.caption(f"{len(ai['dropped'])} quote(s) removed because they were not found word-for-word in the report.")
html(footer(LINKS, "A student learning project by Ilyass Aizzi — a flag is a warning sign, never proof of fraud."))
