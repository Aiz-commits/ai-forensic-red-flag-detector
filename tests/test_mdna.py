import pytest

from forensic.mdna import anonymize, extract_mdna

BODY = " ".join(["Revenue increased due to strong demand and new customers."] * 80)  # ~720 words


def html(*parts):
    return "<html><body>" + "".join(f"<p>{p}</p>" for p in parts) + "</body></html>"


def test_skips_table_of_contents():
    doc = html(
        "Item 7. Management's Discussion and Analysis of Financial Condition 25",
        "Item 7A. Quantitative and Qualitative Disclosures About Market Risk 40",
        "Item 8. Financial Statements 41",
        "Item 7. Management's Discussion and Analysis of Financial Condition and Results of Operations",
        BODY,
        "Item 7A. Quantitative and Qualitative Disclosures About Market Risk",
        "We are exposed to interest rate risk.",
    )
    text = extract_mdna(doc)
    assert "strong demand" in text
    assert "interest rate risk" not in text
    assert len(text.split()) > 500


def test_stops_at_item_8():
    doc = html("ITEM 7. MANAGEMENT'S DISCUSSION AND ANALYSIS", BODY,
               "ITEM 8. FINANCIAL STATEMENTS AND SUPPLEMENTARY DATA", "Balance sheet follows.")
    text = extract_mdna(doc)
    assert "Balance sheet follows" not in text


def test_ignores_quoted_cross_reference():
    doc = html("ITEM 7. Management's Discussion and Analysis", BODY[:300],
               'as described in "Item 8. Financial Statements and Supplementary Data." we restated', BODY,
               "ITEM 7A. Quantitative and Qualitative Disclosures", "Rate risk text.")
    text = extract_mdna(doc)
    assert "we restated" in text and "Rate risk text" not in text


def test_ignores_quoted_start_cross_reference():
    doc = html(
        'Forward-looking statements are discussed in "Item 7. Management\'s Discussion and Analysis".',
        "Item 1A. Risk Factors", BODY.replace("strong demand", "risky business"),
        "Item 7. Management's Discussion and Analysis of Financial Condition", BODY,
        "Item 8. Financial Statements and Supplementary Data", "Balance sheet.")
    text = extract_mdna(doc)
    assert "strong demand" in text and "risky business" not in text


def test_span_containing_risk_factors_heading_rejected():
    doc = html(
        "see Item 7. Management's Discussion for more", "Item 1A. Risk Factors", BODY.replace("strong", "risky"),
        "Item 7. Management's Discussion and Analysis", BODY, "Item 7A. Market Risk", "x")
    text = extract_mdna(doc)
    assert "risky" not in text and "strong demand" in text


def test_quoted_risk_factors_mention_inside_mdna_is_fine():
    doc = html("Item 7. Management's Discussion and Analysis",
               'Risks are described in "Item 1A. Risk Factors" of this report.', BODY,
               "Item 7A. Market Risk", "x")
    assert "strong demand" in extract_mdna(doc)


def test_unquoted_see_risk_factors_mention_is_fine():
    doc = html("Item 7. Management's Discussion and Analysis",
               "For risks, see Item 1A. Risk Factors in this report.", BODY, "Item 7A. Market Risk", "x")
    assert "strong demand" in extract_mdna(doc)


def test_windows_1252_entity_quotes_are_real_quotes():
    doc = html("Item 7. Management&#146;s Discussion and Analysis",
               "risks described in &#147;Item 1A. Risk Factors&#148; above.", BODY, "Item 7A. Market Risk", "x")
    text = extract_mdna(doc)
    assert "Management’s" in text and "“Item 1A" in text


def test_too_short_raises():
    with pytest.raises(ValueError):
        extract_mdna(html("Item 7. Management's Discussion", "Tiny.", "Item 8. Financial Statements"))


def test_anonymize():
    assert anonymize("Acme Corp (ACME) grew", ["Acme Corp", "ACME"]) == "the Company (the Company) grew"


def test_anonymize_whole_words_only():
    assert anonymize("ACME and ACMEX", ["ACME"]) == "the Company and ACMEX"
