"""Small SEC EDGAR client: polite rate limit + on-disk cache (each URL fetched once)."""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import requests


class SecClient:
    def __init__(self, user_agent: str, cache_dir: Path, min_interval: float = 0.15):
        self.user_agent = user_agent
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.min_interval = min_interval
        self._session = requests.Session()
        self._last_call = 0.0

    @classmethod
    def from_env(cls, cache_dir: Path = Path("data/raw")) -> "SecClient":
        agent = os.environ.get("SEC_USER_AGENT", "").strip()
        if not agent:
            raise RuntimeError(
                "Set SEC_USER_AGENT (e.g. 'project-name your@email') - the SEC requires a contact."
            )
        return cls(agent, cache_dir)

    def _cache_path(self, url: str, suffix: str) -> Path:
        return self.cache_dir / (hashlib.sha256(url.encode()).hexdigest() + suffix)

    def _fetch(self, url: str) -> requests.Response:
        wait = self.min_interval - (time.monotonic() - self._last_call)
        if wait > 0:
            time.sleep(wait)
        resp = self._session.get(url, headers={"User-Agent": self.user_agent}, timeout=60)
        self._last_call = time.monotonic()
        resp.raise_for_status()
        return resp

    def get_json(self, url: str) -> dict:
        path = self._cache_path(url, ".json")
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        data = self._fetch(url).json()
        path.write_text(json.dumps(data), encoding="utf-8")
        return data

    def get_text(self, url: str) -> str:
        path = self._cache_path(url, ".v2.txt")  # v2: decoded utf-8 / cp1252 (v1 used requests' Latin-1 guess)
        if path.exists():
            return path.read_text(encoding="utf-8")
        raw = self._fetch(url).content
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("cp1252", errors="replace")
        path.write_text(text, encoding="utf-8")
        return text
