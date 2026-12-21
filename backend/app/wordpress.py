"""Task 3：把文章寫進本機 WordPress（草稿）。

驗證方式：WordPress「應用程式密碼」+ HTTP Basic Auth。
這是後端對 WordPress 的伺服器之間請求，不經過瀏覽器，所以沒有 CORS 問題。
"""

import re

import requests

from . import config


class WordPressError(Exception):
    """發布失敗。訊息是給使用者看的中文，main.py 會轉成 502 回給前端。"""


def publish_draft(title: str, html: str) -> dict:
    if not config.WP_USERNAME or not config.WP_APP_PASSWORD:
        raise WordPressError("後端還沒設定 WordPress 帳號或應用程式密碼（backend/.env）")

    # 用 ?rest_route= 的寫法，不管 WordPress 的固定網址設定成什麼都能用
    url = f"{config.WP_BASE_URL}/?rest_route=/wp/v2/posts"

    # WordPress 會把文章標題顯示成 H1，所以把內文開頭的 <h1> 拿掉，避免重複
    content = re.sub(r"^\s*<h1>.*?</h1>\s*", "", html, count=1, flags=re.S)

    try:
        response = requests.post(
            url,
            auth=(config.WP_USERNAME, config.WP_APP_PASSWORD),  # Basic Auth
            json={"title": title, "content": content, "status": "draft"},
            timeout=15,
        )
    except requests.ConnectionError as e:
        raise WordPressError(f"連不到 WordPress（{config.WP_BASE_URL}），請確認站台有開") from e
    except requests.Timeout as e:
        raise WordPressError("WordPress 回應逾時，請稍後再試") from e

    if response.status_code == 401:
        raise WordPressError("WordPress 帳號或應用程式密碼錯誤")
    if response.status_code == 403:
        raise WordPressError("這個 WordPress 帳號沒有發文權限")
    if response.status_code == 404:
        raise WordPressError("找不到 WordPress REST API，請確認 WP_BASE_URL")
    if not response.ok:
        raise WordPressError(f"WordPress 發布失敗（HTTP {response.status_code}）")

    try:
        post = response.json()
    except ValueError as e:
        raise WordPressError("WordPress 回傳的不是 JSON，請確認 WP_BASE_URL") from e

    return {
        "id": post["id"],
        "status": post["status"],
        "link": post["link"],
        "edit_link": f"{config.WP_BASE_URL}/wp-admin/post.php?post={post['id']}&action=edit",
    }
