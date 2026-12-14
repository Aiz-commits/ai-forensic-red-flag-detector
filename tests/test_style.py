from app.style import card, footer, hero, stat


def test_stat_shows_value_and_label():
    out = stat("25,847", "Calls tested")
    assert 'class="aic-stat"' in out and "25,847" in out and "Calls tested" in out


def test_card_escapes_text():
    out = card("A <b>title</b>", "body & more", icon="📄")
    assert "<b>" not in out and "&lt;b&gt;" in out and "body &amp; more" in out and "📄" in out


def test_hero_highlights_one_word_and_escapes():
    out = hero("Study", "Does <x> ", "tone", " matter?", "Sub text")
    assert "<span>tone</span>" in out and "&lt;x&gt;" in out and "Sub text" in out and "Study" in out


def test_footer_links_open_in_new_tab():
    out = footer([("GitHub", "https://github.com/a?b=1&c=2")], "Not investment advice.")
    assert 'href="https://github.com/a?b=1&amp;c=2"' in out and 'target="_blank"' in out
    assert "Not investment advice." in out
