"""Caching, retrying JSON client for public read-only endpoints. Raw responses are cached on disk so that an
interrupted collection resumes without refetching."""
from __future__ import annotations

import hashlib
import json
import os
import time

import requests

RETRY_STATUS = {429, 500, 502, 503, 504}
BACKOFF_S = (1, 2, 4, 8)


class HttpError(Exception):
    def __init__(self, url, status):
        super().__init__(f"HTTP {status} for {url}")
        self.url, self.status = url, status


class Client:
    def __init__(self, cache_dir: str = "data/raw", session=None, min_interval_s: float = 0.15):
        self.cache_dir = cache_dir
        self.session = session or requests.Session()
        self.min_interval_s = min_interval_s
        self._last = 0.0
        os.makedirs(cache_dir, exist_ok=True)

    def _path(self, url, params):
        key = hashlib.sha256((url + json.dumps(sorted((params or {}).items()), default=str)).encode()).hexdigest()
        return os.path.join(self.cache_dir, key + ".json")

    def get_json(self, url: str, params: dict | None = None, cache: bool = True):
        return self._get(url, params, cache, text=False)

    def get_text(self, url: str, params: dict | None = None, cache: bool = True) -> str:
        return self._get(url, params, cache, text=True)

    def _get(self, url, params, cache, text):
        path = self._path(url, params) + (".txt" if text else "")
        if cache and os.path.exists(path):
            with open(path) as f:
                return f.read() if text else json.load(f)
        for attempt in range(len(BACKOFF_S) + 1):
            wait = self.min_interval_s - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            try:
                r = self.session.get(url, params=params, headers={"Accept-Encoding": "gzip"}, timeout=30)
            except requests.RequestException:
                status = None
            else:
                status = r.status_code
                if status == 200:
                    data = r.text if text else r.json()
                    if cache:
                        tmp = path + ".tmp"
                        with open(tmp, "w") as f:
                            f.write(data) if text else json.dump(data, f)
                        os.replace(tmp, path)
                    return data
                if status not in RETRY_STATUS:
                    raise HttpError(url, status)
            if attempt < len(BACKOFF_S):
                wait = BACKOFF_S[attempt]
                if status == 429:                    # rate limited: honour Retry-After, else back off harder
                    try:
                        wait = float(r.headers.get("Retry-After"))
                    except (TypeError, ValueError, AttributeError):
                        wait = 15 * 2 ** attempt
                time.sleep(wait)
        raise HttpError(url, status)
