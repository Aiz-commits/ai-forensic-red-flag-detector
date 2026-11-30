import pytest
import requests

from forensic.sec_client import SecClient


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload
        self.text = str(payload)

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


def test_from_env_requires_user_agent(monkeypatch, tmp_path):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    with pytest.raises(RuntimeError):
        SecClient.from_env(cache_dir=tmp_path)


def test_second_call_uses_cache(monkeypatch, tmp_path):
    calls = {"n": 0}

    def fake_get(self, url, headers=None, timeout=None):
        calls["n"] += 1
        return FakeResponse({"a": 1})

    monkeypatch.setattr(requests.Session, "get", fake_get)
    client = SecClient("test-agent", tmp_path, min_interval=0)
    url = "https://data.sec.gov/api/xbrl/companyfacts/CIK0000000001.json"
    assert client.get_json(url) == {"a": 1}
    assert client.get_json(url) == {"a": 1}
    assert calls["n"] == 1
    assert any(tmp_path.iterdir())


def test_get_text_decodes_cp1252_when_not_utf8(monkeypatch, tmp_path):
    class Bytes(FakeResponse):
        content = b"Management\x92s discussion"

    monkeypatch.setattr(requests.Session, "get", lambda self, url, headers=None, timeout=None: Bytes({}))
    text = SecClient("ua", tmp_path, min_interval=0).get_text("https://x.test/a.htm")
    assert text == "Management’s discussion"


def test_sends_user_agent(monkeypatch, tmp_path):
    seen = {}

    def fake_get(self, url, headers=None, timeout=None):
        seen.update(headers or {})
        return FakeResponse({"ok": True})

    monkeypatch.setattr(requests.Session, "get", fake_get)
    SecClient("test-agent", tmp_path, min_interval=0).get_json("https://x.test/a.json")
    assert seen["User-Agent"] == "test-agent"
