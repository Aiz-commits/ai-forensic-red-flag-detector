import pandas as pd

from forensic.evaluate import evaluate

ROWS = pd.DataFrame([
    {"ticker": "F1", "role": "fraud", "m_flag": False, "z_distress": True},
    {"ticker": "F2", "role": "fraud", "m_flag": False, "z_distress": False},
    {"ticker": "P1", "role": "peer", "m_flag": True, "z_distress": False},
    {"ticker": "P2", "role": "peer", "m_flag": None, "z_distress": None},
])


def flags(df, ticker):
    return df.set_index("ticker").loc[ticker]


def test_formula_flag_or_logic():
    df, _ = evaluate(ROWS)
    assert bool(flags(df, "F1").formula_flag) is True
    assert bool(flags(df, "F2").formula_flag) is False


def test_counts():
    _, s = evaluate(ROWS)
    assert s["formulas"] == {"frauds_flagged": 1, "frauds_total": 2, "peers_flagged": 1,
                             "peers_total": 1, "not_computable": 1}


def test_not_computable_counted():
    df, _ = evaluate(ROWS)
    assert flags(df, "P2").formula_flag is None


def test_one_score_missing_uses_the_other():
    rows = pd.DataFrame([{"ticker": "X", "role": "fraud", "m_flag": None, "z_distress": True}])
    df, _ = evaluate(rows)
    assert bool(flags(df, "X").formula_flag) is True


def test_combined_rules():
    rows = pd.DataFrame([
        {"ticker": "A", "role": "fraud", "m_flag": True, "z_distress": False},
        {"ticker": "B", "role": "fraud", "m_flag": False, "z_distress": False},
    ])
    df, _ = evaluate(rows, {"A": 5, "B": 7})
    a, b = flags(df, "A"), flags(df, "B")
    assert a.combined_and is True and a.combined_or is True   # formula alone satisfies OR
    assert b.combined_or is True and b.combined_and is False   # AI 7 alone satisfies OR, not AND


def test_combined_unknown_when_ai_missing_and_formula_false():
    rows = pd.DataFrame([{"ticker": "C", "role": "peer", "m_flag": False, "z_distress": False}])
    df, _ = evaluate(rows, {})
    c = flags(df, "C")
    assert c.combined_or is None and c.combined_and is False


def test_without_ai():
    df, s = evaluate(ROWS)
    assert df.ai_flag.isna().all()
    assert s["ai"]["frauds_total"] == 0 and s["ai"]["not_computable"] == 4
