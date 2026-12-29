import pytest

from pwb import http


class FakeResp:
    def __init__(self, status, payload):
        self.status_code = status
        self._p = payload

    def json(self):
        return self._p

    @property
    def text(self):
        return self._p


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append({"url": url, "params": params, "headers": headers})
        return self.responses.pop(0)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(http.time, "sleep", lambda s: None)


def test_second_call_uses_cache(tmp_path):
    s = FakeSession([FakeResp(200, {"a": 1})])
    c = http.Client(cache_dir=str(tmp_path), session=s)
    assert c.get_json("https://x/y", {"b": 2}) == {"a": 1}
    assert http.Client(cache_dir=str(tmp_path), session=s).get_json("https://x/y", {"b": 2}) == {"a": 1}
    assert len(s.calls) == 1


def test_retries_then_succeeds(tmp_path):
    s = FakeSession([FakeResp(503, {}), FakeResp(503, {}), FakeResp(200, [1])])
    assert http.Client(cache_dir=str(tmp_path), session=s).get_json("https://x") == [1]
    assert len(s.calls) == 3


def test_gzip_header_sent(tmp_path):
    s = FakeSession([FakeResp(200, {})])
    http.Client(cache_dir=str(tmp_path), session=s).get_json("https://x")
    assert s.calls[0]["headers"]["Accept-Encoding"] == "gzip"


def test_404_raises_without_retry(tmp_path):
    s = FakeSession([FakeResp(404, {})])
    with pytest.raises(http.HttpError):
        http.Client(cache_dir=str(tmp_path), session=s).get_json("https://x")
    assert len(s.calls) == 1


def test_get_text_cached(tmp_path):
    s = FakeSession([FakeResp(200, "a,b\n1,2\n")])
    c = http.Client(cache_dir=str(tmp_path), session=s)
    assert c.get_text("https://x/csv", {"q": 1}) == "a,b\n1,2\n"
    assert c.get_text("https://x/csv", {"q": 1}) == "a,b\n1,2\n"
    assert len(s.calls) == 1


def test_retry_after_header_is_honoured(tmp_path, monkeypatch):
    waits = []
    monkeypatch.setattr(http.time, "sleep", waits.append)
    r = FakeResp(429, {})
    r.headers = {"Retry-After": "7"}
    s = FakeSession([r, FakeResp(200, [1])])
    assert http.Client(cache_dir=str(tmp_path), session=s, min_interval_s=0).get_json("https://x") == [1]
    assert 7 in waits
