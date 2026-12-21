"""呼叫 Claude 的共用函式。兩個 skill 都透過 generate() 呼叫模型。"""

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


def generate(
    system: str,
    user: str,
    *,
    json_schema: dict | None = None,
    max_tokens: int = 16000,
) -> str:
    """送出一次請求，回傳模型輸出的文字。

    json_schema：有給的話會開啟 Structured Outputs，模型的輸出被限制成符合這個 schema 的 JSON。
    """
    output_config: dict = {"effort": "medium"}  # 思考深度：low / medium / high
    if json_schema is not None:
        output_config["format"] = {"type": "json_schema", "schema": json_schema}

    started = time.perf_counter()
    try:
        response = _get_client().beta.messages.create(
            model=config.ANTHROPIC_MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config=output_config,
            # 如果模型因為安全規則拒答，伺服器會自動換替代模型重跑一次
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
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
        # 額度不足（credit balance is too low）也是 400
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
    print(
        f"[Claude] {response.model}｜輸入 {response.usage.input_tokens} tokens"
        f"｜輸出 {response.usage.output_tokens} tokens｜{time.perf_counter() - started:.1f} 秒",
        flush=True,
    )

    if response.stop_reason == "refusal":
        raise LLMError("模型拒絕處理這個主題，請換個主題再試")
    if response.stop_reason == "max_tokens":
        raise LLMError("輸出太長被截斷了，請重試")

    # content 裡可能有 thinking 區塊，只取 text 區塊
    text = "".join(block.text for block in response.content if block.type == "text")
    if not text.strip():
        raise LLMError("模型沒有回傳內容，請重試")
    return text
