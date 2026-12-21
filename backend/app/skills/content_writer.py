"""Skill 2：內文生成（Content Writer）

輸入：主題 + 關鍵字 + Step 1 的大綱（+ 選填的品牌、行動呼籲）
輸出：HTML 文章

怎麼確保輸出是合法 HTML：
1. Prompt：明確列出只能用的標籤，禁止 Markdown 和 ``` 圍欄
2. 後處理 clean_html()：去圍欄 → nh3 白名單清洗 → 檢查必要標籤
"""

import re
import time

import nh3

from .. import config
from ..llm import LLMError, generate
from ..schemas import Article, ArticleRequest, Outline
from . import user_context

# 文章裡只允許這些標籤，其他一律被清掉（也順便擋掉 <script> 這類 XSS）
ALLOWED_TAGS = {"h1", "h2", "p", "ul", "li", "strong"}

SYSTEM_PROMPT = """你是專業的繁體中文 SEO 文案寫手，依照給你的大綱寫出完整文章。

內容要求：
- <h1> 後面先寫 1 到 2 個 <p> 的開場，點出讀者的問題和這篇文章能帶來什麼；主關鍵字要出現在第一個 <p> 裡。
- 接著嚴格依照大綱的段落順序，每個段落用大綱的 heading 當 <h2>。
- 每個段落寫 2 到 3 個 <p>，大綱的 points 都要寫到；適合條列的地方用 <ul><li>。
- 關鍵字要自然地出現在內文，不要硬塞。
- 不要編造統計數字、調查結果、研究或引用來源；需要舉例時用一般性的描述（例如「不少店家」），不要寫出看似精確的百分比。
- 全文大約 1200 到 1800 字，繁體中文（台灣用語），語氣專業但好讀。

行銷設定（使用者有提供才適用）：
- <brand>：在大綱安排的段落自然地提到 1 到 2 次，用 <strong> 標示品牌名稱。只能說它能幫上什麼忙，不要編造具體功能、價格、優惠或成效數字。
- <cta>：文章最後一個 <p> 要用這個行動收尾，可以改寫得更自然，但意思不能變。
- 沒有提供的話，最後一段寫一般性的下一步建議。

格式要求（一定要遵守）：
- 只輸出 HTML 本體，第一個標籤是 <h1>，內容就是大綱的 title。
- 只能使用這些標籤：<h1>、<h2>、<p>、<ul>、<li>、<strong>，而且不要加任何屬性。
- 不要輸出 <html>、<head>、<body>，不要用 Markdown，不要用 ``` 包起來。
- HTML 前後不要加任何說明文字。"""


def write_article(req: ArticleRequest) -> Article:
    outline = req.outline
    if config.LLM_MODE == "mock":
        return _mock_article(req)

    user_prompt = (
        f"{user_context(req)}\n"
        # 研究摘要和參考來源只是給前端看的，不放進 Step 2 的 prompt
        f"<outline>\n{outline.model_dump_json(indent=2, exclude={'research_notes', 'references'})}\n</outline>\n\n"
        "請依照上面的大綱寫出完整文章。"
    )
    raw = generate(SYSTEM_PROMPT, user_prompt, max_tokens=16000)
    return _to_article(outline, clean_html(raw))


def _to_article(outline: Outline, html: str) -> Article:
    # 標題、網址代稱、摘要都沿用大綱，確保預覽和 WordPress 上的一致
    return Article(
        title=outline.title,
        slug=outline.slug,
        meta_description=outline.meta_description,
        html=html,
    )


def clean_html(raw: str) -> str:
    text = raw.strip()

    # 1. 模型偶爾還是會用 ```html ... ``` 包起來，把頭尾的圍欄去掉
    text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    # 2. 白名單清洗：不在 ALLOWED_TAGS 的標籤會被移除（文字保留），
    #    <script>、<style> 連裡面的內容一起刪掉；所有屬性都拿掉
    html = nh3.clean(text, tags=ALLOWED_TAGS, attributes={})

    # 3. 最基本的結構檢查
    if "<h2>" not in html or "<p>" not in html:
        raise LLMError("文章格式不正確（缺少段落標題或內文），請重試")
    return html.strip()


def _mock_article(req: ArticleRequest) -> Article:
    time.sleep(1.5)
    outline = req.outline
    parts = [f"<h1>{outline.title}</h1>", f"<p>{outline.meta_description}</p>"]
    for section in outline.sections:
        parts.append(f"<h2>{section.heading}</h2>")
        parts.append("<p>（這是 mock 模式的假內文。把 backend/.env 的 LLM_MODE 改成 claude 就會真的生成。）</p>")
        parts.append("<ul>" + "".join(f"<li>{p}</li>" for p in section.points) + "</ul>")
    if req.cta:
        parts.append(f"<p>{req.cta}</p>")
    return _to_article(outline, clean_html("\n".join(parts)))
