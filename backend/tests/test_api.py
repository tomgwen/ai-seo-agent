"""API 層：錯誤有沒有轉成前端讀得懂的 {"detail": ...}、CORS 有沒有設定對。"""

import pytest
from fastapi.testclient import TestClient

from app import main
from app.materials import MaterialsError
from app.wordpress import WordPressError


@pytest.fixture
def client():
    return TestClient(main.app)


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok", "llm_mode": "mock", "model": None}


def test_blank_topic_returns_422(client):
    response = client.post("/api/outline", json={"topic": "  ", "keywords": ["k"]})
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)  # 前端 api.js 會把這個陣列整理成中文訊息


def test_outline_and_article_in_mock_mode(client):
    payload = {"topic": "咖啡豆保存", "keywords": ["咖啡豆", "保存"], "cta": "預約試喝"}
    outline = client.post("/api/outline", json=payload).json()
    assert outline["title"].startswith("【MOCK】")

    # Step 2：大綱放在 request body 送回去（不用資料庫）
    article = client.post("/api/article", json={**payload, "outline": outline}).json()
    assert article["title"] == outline["title"]
    assert "<h2>" in article["html"]


def test_wordpress_error_becomes_502_with_message(client, monkeypatch):
    def fail(*args, **kwargs):
        raise WordPressError("WordPress 帳號或應用程式密碼錯誤")

    monkeypatch.setattr(main, "publish_draft", fail)
    response = client.post("/api/publish", json={"title": "t", "html": "<h2>a</h2><p>b</p>"})
    assert response.status_code == 502
    assert response.json() == {"detail": "WordPress 帳號或應用程式密碼錯誤"}


def test_materials_error_becomes_500_with_message(client, monkeypatch):
    def fail():
        raise MaterialsError("找不到公司資料夾")

    monkeypatch.setattr(main, "suggest_topics", fail)
    response = client.post("/api/topics")
    assert response.status_code == 500
    assert response.json() == {"detail": "找不到公司資料夾"}


def test_cors_allows_only_the_frontend(client):
    def preflight(origin):
        return client.options(
            "/api/outline",
            headers={"Origin": origin, "Access-Control-Request-Method": "POST"},
        )

    allowed = preflight("http://localhost:5173")
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"

    blocked = preflight("https://evil.test")
    assert "access-control-allow-origin" not in blocked.headers
