"""WordPress 串接：送出的內容對不對、各種錯誤有沒有轉成看得懂的中文。"""

import pytest
import requests

from app import config
from app.wordpress import WordPressError, list_post_titles, publish_draft
from tests.conftest import FakeResponse

CREATED = FakeResponse(201, {"id": 42, "status": "draft", "link": "http://wordpress.test/?p=42"})


def test_publish_sends_a_draft_with_slug_and_excerpt(fake_wordpress):
    calls = fake_wordpress(CREATED)
    result = publish_draft("標題", "<h1>標題</h1>\n<h2>a</h2><p>b</p>", slug="coffee", excerpt="摘要")

    [call] = calls
    assert call["method"] == "post"
    assert call["url"] == "http://wordpress.test/?rest_route=/wp/v2/posts"
    assert call["auth"] == ("tester", "test test test test test test")  # 應用程式密碼 + Basic Auth
    assert call["json"] == {
        "title": "標題",
        "content": "<h2>a</h2><p>b</p>",  # 開頭的 <h1> 拿掉，避免和 WordPress 的標題重複
        "status": "draft",
        "slug": "coffee",
        "excerpt": "摘要",
    }
    assert result["id"] == 42
    assert result["edit_link"] == "http://wordpress.test/wp-admin/post.php?post=42&action=edit"


def test_publish_without_slug_and_excerpt_does_not_send_them(fake_wordpress):
    calls = fake_wordpress(CREATED)
    publish_draft("標題", "<h2>a</h2><p>b</p>")
    assert "slug" not in calls[0]["json"]
    assert "excerpt" not in calls[0]["json"]


@pytest.mark.parametrize(
    "status, message",
    [
        (401, "WordPress 帳號或應用程式密碼錯誤"),
        (403, "這個 WordPress 帳號沒有發文權限"),
        (404, "找不到 WordPress REST API"),
        (500, "WordPress 發文失敗（HTTP 500）"),
    ],
)
def test_publish_errors_become_readable_messages(fake_wordpress, status, message):
    fake_wordpress(FakeResponse(status, {"code": "error"}))
    with pytest.raises(WordPressError, match=message):
        publish_draft("t", "<h2>a</h2><p>b</p>")


@pytest.mark.parametrize(
    "error, message",
    [
        (requests.ConnectionError(), "連不到 WordPress"),
        (requests.Timeout(), "WordPress 回應逾時"),
    ],
)
def test_network_errors_become_readable_messages(fake_wordpress, error, message):
    fake_wordpress(error=error)
    with pytest.raises(WordPressError, match=message):
        publish_draft("t", "<h2>a</h2><p>b</p>")


def test_non_json_response_is_reported(fake_wordpress):
    fake_wordpress(FakeResponse(200, None))
    with pytest.raises(WordPressError, match="不是 JSON"):
        publish_draft("t", "<h2>a</h2><p>b</p>")


def test_missing_credentials_fail_before_sending(monkeypatch, fake_wordpress):
    monkeypatch.setattr(config, "WP_APP_PASSWORD", "")
    calls = fake_wordpress(CREATED)
    with pytest.raises(WordPressError, match="還沒設定"):
        publish_draft("t", "<h2>a</h2><p>b</p>")
    assert calls == []


def test_list_post_titles_reads_drafts_and_unescapes_titles(fake_wordpress):
    posts = [{"title": {"rendered": "咖啡 &#8211; 保存"}}, {"title": {"rendered": "  "}}, {"title": {"rendered": "A &amp; B"}}]
    calls = fake_wordpress(FakeResponse(200, posts))

    assert list_post_titles() == ["咖啡 – 保存", "A & B"]  # HTML 實體轉回來、空標題拿掉
    assert calls[0]["method"] == "get"
    assert calls[0]["params"]["status"] == "publish,draft"


def test_wrong_password_when_listing_drafts(fake_wordpress):
    # 踩雷紀錄：密碼錯時 WordPress 把請求當成「沒登入」，讀草稿回的是 400 而不是 401
    fake_wordpress(FakeResponse(400, {"code": "rest_invalid_param"}))
    with pytest.raises(WordPressError, match="帳號或應用程式密碼錯誤"):
        list_post_titles()
