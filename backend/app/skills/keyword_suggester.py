"""輔助 Skill：推薦相關關鍵字

輸入：主題 +（選填）已經有的關鍵字
輸出：8 個延伸關鍵字（長尾關鍵字、相關問題、同義說法）

限制：這是模型「推測」使用者可能會搜尋的字，沒有真實的搜尋量數據。
要有搜尋量，得另外串 Google Keyword Planner 這類工具。
"""

import json
import time

from .. import config
from ..llm import LLMError, generate
from ..schemas import KeywordRequest

MAX_SUGGESTIONS = 8

KEYWORD_SCHEMA = {
    "type": "object",
    "properties": {
        "suggestions": {
            "type": "array",
            "items": {"type": "string"},
            "description": "推薦的關鍵字",
        }
    },
    "required": ["suggestions"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = f"""你是 SEO 關鍵字研究員，替繁體中文（台灣）的行銷文章推薦關鍵字。

根據主題，推薦 {MAX_SUGGESTIONS} 個台灣使用者實際可能在 Google 搜尋的延伸關鍵字，混合以下類型：
- 長尾關鍵字（主題 + 更具體的需求，例如「推薦」「費用」「怎麼選」）
- 讀者常問的問題（例如「…是什麼」「…要注意什麼」）
- 同義或相近的說法

規則：
- 每個關鍵字 2 到 15 個字，用台灣常見的說法。
- 不要和使用者已經有的關鍵字重複，也不要只是換個語序。
- 不要推薦品牌名稱或人名。"""


def suggest_keywords(req: KeywordRequest) -> list[str]:
    if config.LLM_MODE == "mock":
        return _mock_suggestions(req)

    user_prompt = f"<topic>{req.topic}</topic>"
    if req.keywords:
        user_prompt += f"\n<existing_keywords>{'、'.join(req.keywords)}</existing_keywords>"

    # 簡單的任務：effort 用 low，比較快也比較便宜
    raw = generate(SYSTEM_PROMPT, user_prompt, json_schema=KEYWORD_SCHEMA, max_tokens=4000, effort="low")
    try:
        suggestions = json.loads(raw)["suggestions"]
    except (ValueError, KeyError, TypeError) as e:
        raise LLMError("關鍵字推薦的格式不正確，請重試") from e
    return _clean(suggestions, req.keywords)


def _clean(suggestions: list, existing: list[str]) -> list[str]:
    # 去空白、去重複、拿掉已經有的關鍵字（模型偶爾還是會重複）
    existing_set = set(existing)
    cleaned = []
    for s in suggestions:
        if isinstance(s, str):
            s = s.strip()
            if s and s not in existing_set and s not in cleaned:
                cleaned.append(s)
    return cleaned[:MAX_SUGGESTIONS]


def _mock_suggestions(req: KeywordRequest) -> list[str]:
    time.sleep(0.8)
    t = req.topic
    return _clean(
        [f"{t}推薦", f"{t}是什麼", f"{t}注意事項", f"{t}費用", f"{t}怎麼選", f"{t}比較"],
        req.keywords,
    )
