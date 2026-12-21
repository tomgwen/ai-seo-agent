"""Task 3：把文章寫進本機 WordPress（草稿）；自動選題時也會讀已有的文章標題。

驗證方式：WordPress「應用程式密碼」+ HTTP Basic Auth。
這是後端對 WordPress 的伺服器之間請求，不經過瀏覽器，所以沒有 CORS 問題。
"""

import re
from html import unescape  # publish_draft 有參數叫 html，所以只匯入函式，避免名稱衝突

import requests

from . import config


class WordPressError(Exception):
    """WordPress 操作失敗（發文、讀文章）。訊息是給使用者看的中文，main.py 會轉成 502 回給前端。"""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code  # WordPress 回的 HTTP 狀態碼（連不到就是 None）


def publish_draft(title: str, html: str, slug: str = "", excerpt: str = "") -> dict:
    """excerpt：WordPress 本身沒有 meta description 欄位，先存成文章「摘要」。
    很多佈景主題會在文章列表顯示摘要；裝了 Yoast 這類 SEO 外掛的話，要另外寫進外掛的欄位。
    """
    # 用 ?rest_route= 的寫法，不管 WordPress 的固定網址設定成什麼都能用
    url = f"{config.WP_BASE_URL}/?rest_route=/wp/v2/posts"

    # WordPress 會把文章標題顯示成 H1，所以把內文開頭的 <h1> 拿掉，避免重複
    content = re.sub(r"^\s*<h1>.*?</h1>\s*", "", html, count=1, flags=re.S)

    payload = {"title": title, "content": content, "status": "draft"}
    if slug:
        payload["slug"] = slug  # 英文網址代稱，例如 /ai-content-marketing-guide/
    if excerpt:
        payload["excerpt"] = excerpt

    post = _request("post", url, action="發文", json=payload)
    return {
        "id": post["id"],
        "status": post["status"],
        "link": post["link"],
        "edit_link": f"{config.WP_BASE_URL}/wp-admin/post.php?post={post['id']}&action=edit",
    }


def list_post_titles(limit: int = 50) -> list[str]:
    """讀 WordPress 上已經有的文章標題（已發布 + 草稿），自動選題時用來避免寫重複的主題。

    讀草稿需要登入，所以一樣帶應用程式密碼。
    """
    url = f"{config.WP_BASE_URL}/?rest_route=/wp/v2/posts"
    params = {
        "per_page": limit,
        "status": "publish,draft",
        "orderby": "date",
        "_fields": "title",  # 只拿標題，回應比較小
    }
    try:
        posts = _request("get", url, action="讀取文章", params=params)
    except WordPressError as e:
        # 踩雷紀錄：密碼錯的時候，WordPress 不會回 401，而是把這次請求當成「沒登入」。
        # 沒登入不能讀草稿，所以回的是 400（status 參數無效），要自己轉成看得懂的訊息。
        if e.status_code == 400:
            raise WordPressError("WordPress 帳號或應用程式密碼錯誤，或這個帳號不能讀草稿", 400) from e
        raise
    # 標題裡的特殊字元會被轉成 HTML 實體（例如 &#8211;），要轉回來
    titles = [unescape(p["title"]["rendered"]).strip() for p in posts]
    return [t for t in titles if t]


def _request(method: str, url: str, *, action: str, **kwargs):
    """送出請求並把各種失敗轉成中文的 WordPressError，成功時回傳 JSON。"""
    if not config.WP_USERNAME or not config.WP_APP_PASSWORD:
        raise WordPressError("後端還沒設定 WordPress 帳號或應用程式密碼（backend/.env）")

    try:
        response = requests.request(
            method,
            url,
            auth=(config.WP_USERNAME, config.WP_APP_PASSWORD),  # Basic Auth
            timeout=15,
            **kwargs,
        )
    except requests.ConnectionError as e:
        raise WordPressError(f"連不到 WordPress（{config.WP_BASE_URL}），請確認站台有開") from e
    except requests.Timeout as e:
        raise WordPressError("WordPress 回應逾時，請稍後再試") from e

    if response.status_code == 401:
        raise WordPressError("WordPress 帳號或應用程式密碼錯誤", 401)
    if response.status_code == 403:
        raise WordPressError(f"這個 WordPress 帳號沒有{action}權限", 403)
    if response.status_code == 404:
        raise WordPressError("找不到 WordPress REST API，請確認 WP_BASE_URL", 404)
    if not response.ok:
        raise WordPressError(f"WordPress {action}失敗（HTTP {response.status_code}）", response.status_code)

    try:
        return response.json()
    except ValueError as e:
        raise WordPressError("WordPress 回傳的不是 JSON，請確認 WP_BASE_URL") from e
