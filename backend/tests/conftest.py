"""所有測試共用的設定。

最重要的一點：測試絕對不會真的呼叫 Claude 或連到 WordPress，
所以不花錢、不用網路，也不受 backend/.env 的內容影響。
"""

import time

import pytest
import requests

from app import config, llm


class FakeResponse:
    """假的 requests 回應，用來模擬 WordPress 回了什麼。"""

    def __init__(self, status_code: int, data=None):
        self.status_code = status_code
        self.ok = 200 <= status_code < 300
        self._data = data

    def json(self):
        if self._data is None:
            raise ValueError("not json")
        return self._data


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    # 不管 .env 寫什麼，測試一律用 mock 模式和假的 WordPress 設定
    monkeypatch.setattr(config, "LLM_MODE", "mock")
    monkeypatch.setattr(config, "WP_BASE_URL", "http://wordpress.test")
    monkeypatch.setattr(config, "WP_USERNAME", "tester")
    monkeypatch.setattr(config, "WP_APP_PASSWORD", "test test test test test test")

    def no_claude(**kwargs):
        raise AssertionError("測試不應該呼叫 Claude")

    def no_network(*args, **kwargs):
        raise AssertionError("測試不應該連到 WordPress，請用 fake_wordpress")

    monkeypatch.setattr(llm, "_create", no_claude)
    monkeypatch.setattr(requests, "request", no_network)
    # mock 模式會故意等 1 秒左右讓畫面看得到進度，測試不用等
    monkeypatch.setattr(time, "sleep", lambda seconds: None)


@pytest.fixture
def fake_wordpress(monkeypatch):
    """讓 WordPress 回傳指定的結果，並記錄送出了哪些請求。

    用法：calls = fake_wordpress(FakeResponse(201, {...}))
          calls = fake_wordpress(error=requests.ConnectionError())
    """

    def install(response: FakeResponse | None = None, error: Exception | None = None):
        calls = []

        def fake_request(method, url, **kwargs):
            calls.append({"method": method, "url": url, **kwargs})
            if error is not None:
                raise error
            return response

        monkeypatch.setattr(requests, "request", fake_request)
        return calls

    return install
