"""The public pages must never show a real company name, ticker or identifying SEC link."""
import re
from pathlib import Path

from streamlit.testing.v1 import AppTest

from app.data import load_cases
from app.hidden_names import LINKED_NAMES

APP = Path(__file__).resolve().parents[1] / "app"
CASES = load_cases()
WORDS = [n.split()[0] for n in CASES.name] + ["Kraft", "Super Micro", "CytRx", "Iconix", "Knight Transportation", "sec.gov"]
WORDS = [w for w in WORDS if w not in ("Super", "Knight", "Hub", "Liquidity")] + ["Hub Group", "Liquidity Services"]
BANNED = re.compile(r"\b(" + "|".join(map(re.escape, [*WORDS, *CASES.ticker, *LINKED_NAMES])) + r")\b")


def shown(at):
    """Everything the browser receives: element protos include chart data, options, links and captions."""
    assert not at.exception
    return "\n".join(str(el.proto) for el in at.main) + "\n".join(str(el.proto) for el in at.sidebar)


def test_home_and_method_hide_names(monkeypatch):
    monkeypatch.syspath_prepend(str(APP))
    home = shown(AppTest.from_file(str(APP / "Home.py"), default_timeout=30).run())
    assert "Company 07" in home  # the chart's hover labels are part of what is checked
    assert not BANNED.findall(home)
    assert not BANNED.findall(shown(AppTest.from_file(str(APP / "pages/2_Method.py"), default_timeout=30).run()))


def test_every_company_page_hides_names(monkeypatch):
    monkeypatch.syspath_prepend(str(APP))
    at = AppTest.from_file(str(APP / "pages/1_Company.py"), default_timeout=30).run()
    for option in list(at.selectbox[0].options):
        at.selectbox[0].set_value(option).run()
        assert at.title[0].value == option
        assert not BANNED.findall(shown(at)), option
