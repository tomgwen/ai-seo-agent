"""呼叫 Claude 的共用函式。

- generate()：一般呼叫（大綱、文章、推薦關鍵字）
- research()：開啟網路搜尋工具的呼叫（網路研究）
兩個都經過 _create()，錯誤處理和用量紀錄只寫一次。
"""

import time

import anthropic

from . import config


class LLMError(Exception):
    """呼叫模型失敗。訊息是給使用者看的中文，main.py 會轉成 502 回給前端。"""


_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    # 不帶參數：SDK 會自己找 ANTHROPIC_API_KEY 環境變數，或 `ant auth login` 的登入資訊
    global _client
    if _client is None:
        _client = anthropic.Anthropic()
    return _client


def _create(**kwargs):
    """送出一次請求：統一處理錯誤、印出用量、檢查是不是被拒答或截斷。"""
    started = time.perf_counter()
    try:
        response = _get_client().beta.messages.create(
            model=config.ANTHROPIC_MODEL,
            # 如果模型因為安全規則拒答，伺服器會自動換替代模型重跑一次
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            **kwargs,
        )
    # 由具體到廣泛依序捕捉，才知道是哪一種錯
    except anthropic.AuthenticationError as e:
        raise LLMError("Claude API 驗證失敗：請檢查 ANTHROPIC_API_KEY 或重新 ant auth login") from e
    except anthropic.PermissionDeniedError as e:
        raise LLMError("這組 Claude API 憑證沒有權限使用這個模型") from e
    except anthropic.NotFoundError as e:
        raise LLMError(f"找不到模型 {config.ANTHROPIC_MODEL}，請檢查 ANTHROPIC_MODEL") from e
    except anthropic.RateLimitError as e:
        raise LLMError("Claude API 請求太頻繁，請稍後再試") from e
    except anthropic.BadRequestError as e:
        # 額度不足（credit balance is too low）、組織關閉了網路搜尋，也都是 400
        raise LLMError(f"Claude API 拒絕了請求：{e.message}") from e
    except anthropic.APIStatusError as e:
        raise LLMError(f"Claude API 錯誤（HTTP {e.status_code}），請稍後再試") from e
    except anthropic.APIConnectionError as e:
        raise LLMError("連不到 Claude API，請檢查網路") from e
    except TypeError as e:
        # SDK 找不到任何憑證時會丟 TypeError
        raise LLMError(
            "還沒設定 Claude API 憑證：請執行 ant auth login，或在 backend/.env 設定 ANTHROPIC_API_KEY"
        ) from e
    except anthropic.AnthropicError as e:
        raise LLMError(f"Claude API 設定有問題：{e}") from e

    # 在後端終端機印出用量，方便掌握費用和速度
    usage = response.usage
    searches = getattr(getattr(usage, "server_tool_use", None), "web_search_requests", None)
    print(
        f"[Claude] {response.model}｜輸入 {usage.input_tokens} tokens"
        f"｜輸出 {usage.output_tokens} tokens"
        + (f"｜搜尋 {searches} 次" if searches else "")
        + f"｜{time.perf_counter() - started:.1f} 秒",
        flush=True,
    )

    if response.stop_reason == "refusal":
        raise LLMError("模型拒絕處理這個主題，請換個主題再試")
    if response.stop_reason == "max_tokens":
        raise LLMError("輸出太長被截斷了，請重試")
    return response


def _text_of(responses) -> str:
    # content 裡可能有 thinking、搜尋結果等區塊，只取 text 區塊
    text = "".join(block.text for r in responses for block in r.content if block.type == "text")
    if not text.strip():
        raise LLMError("模型沒有回傳內容，請重試")
    return text


def generate(
    system: str,
    user: str,
    *,
    json_schema: dict | None = None,
    max_tokens: int = 16000,
    effort: str = "medium",
) -> str:
    """送出一次請求，回傳模型輸出的文字。

    json_schema：有給的話會開啟 Structured Outputs，模型的輸出被限制成符合這個 schema 的 JSON。
    effort：思考深度（low / medium / high），簡單的任務用 low 比較快、比較便宜。
    """
    output_config: dict = {"effort": effort}
    if json_schema is not None:
        output_config["format"] = {"type": "json_schema", "schema": json_schema}

    response = _create(
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
        output_config=output_config,
    )
    return _text_of([response])


# Claude 內建的網路搜尋工具：搜尋在 Anthropic 的伺服器上執行，我們不用自己串搜尋引擎。
# user_location 讓搜尋結果以台灣為主。
WEB_SEARCH_TOOL = {
    "type": "web_search_20260318",
    "name": "web_search",
    "user_location": {"type": "approximate", "country": "TW", "timezone": "Asia/Taipei"},
}

MAX_RESUMES = 5


def research(system: str, user: str, *, max_searches: int = 3, max_tokens: int = 8000) -> tuple[str, list[dict]]:
    """開啟網路搜尋，回傳（研究摘要, 參考來源清單）。

    注意：網路搜尋的結果一定會附引用來源，而引用和 Structured Outputs 不能同時用，
    所以這裡只拿純文字摘要，JSON 大綱交給下一次呼叫產生。
    """
    tool = {**WEB_SEARCH_TOOL, "max_uses": max_searches}  # max_uses：最多搜尋幾次，控制費用
    messages = [{"role": "user", "content": user}]
    responses = []
    container = None

    for _ in range(MAX_RESUMES):
        extra = {"container": container} if container else {}
        response = _create(
            max_tokens=max_tokens,
            system=system,
            messages=messages,
            tools=[tool],
            output_config={"effort": "medium"},
            **extra,
        )
        responses.append(response)
        # 搜尋結果會在伺服器的程式執行環境裡先過濾；續跑時要帶同一個環境的 id
        if getattr(response, "container", None):
            container = response.container.id
        # pause_turn：伺服器端的搜尋流程跑太久先暫停，把回應原封不動送回去就會接著跑
        if response.stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": response.content})
    else:
        raise LLMError("網路研究花太久了，請關掉「網路研究」再試一次")

    return _text_of(responses), _sources_of(responses)


def _sources_of(responses, limit: int = 8) -> list[dict]:
    """從回應裡整理出參考來源。

    優先用摘要裡實際引用的來源；沒有引用的話，退而用搜尋到的結果。
    網址一律來自 API 回傳的搜尋結果，不是模型自己寫的，所以不會有編造的連結。
    """
    cited, searched = [], []
    for r in responses:
        for block in r.content:
            if block.type == "text":
                for c in getattr(block, "citations", None) or []:
                    cited.append((getattr(c, "title", "") or "", getattr(c, "url", "") or ""))
            elif block.type == "web_search_tool_result" and isinstance(block.content, list):
                for item in block.content:
                    searched.append((getattr(item, "title", "") or "", getattr(item, "url", "") or ""))

    sources, seen = [], set()
    for title, url in cited or searched:
        # 只留 http/https 的網址，前端會把它做成連結
        if url.startswith(("http://", "https://")) and url not in seen:
            seen.add(url)
            sources.append({"title": title or url, "url": url})
    return sources[:limit]
