"""Skill 1：大綱規劃（Outline Planner）

輸入：主題 + 關鍵字
輸出：JSON 大綱（標題、摘要、段落）

怎麼讓輸出穩定是 JSON（三層保護）：
1. API 層：Structured Outputs，用 OUTLINE_SCHEMA 限制模型輸出的格式
2. Prompt 層：SYSTEM_PROMPT 說清楚每個欄位要寫什麼
3. 程式層：Outline.model_validate_json() 再驗證一次，不合格就報錯
"""

import time

from pydantic import ValidationError

from .. import config
from ..llm import LLMError, generate
from ..schemas import Outline, Section

OUTLINE_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "description": "文章標題（會成為 H1）"},
        "meta_description": {"type": "string", "description": "搜尋結果顯示的摘要"},
        "sections": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "heading": {"type": "string", "description": "段落小標題（會成為 H2）"},
                    "points": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "這個段落要寫的重點",
                    },
                },
                "required": ["heading", "points"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["title", "meta_description", "sections"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = """你是資深的 SEO 內容策略師，負責替繁體中文的行銷文章規劃大綱。

欄位規則：
- title：讓人想點的標題，必須包含主關鍵字（使用者給的第一個關鍵字），30 個字以內。
  標題的承諾要和段落對得上：如果標題寫「5 個步驟」「3 種方法」，sections 裡就要有對應數量、對應寫法的段落；對不上就不要在標題放數字。
- meta_description：80 到 120 個字（不要超過 120 字）的摘要，自然帶入主關鍵字。
- sections：3 到 6 個段落，依讀者的閱讀邏輯排序（例如：問題 → 原因 → 解法 → 行動）。
  - heading：段落小標題，盡量自然地帶入其他關鍵字。
  - points：這個段落要寫的 2 到 4 個重點，每個重點一句話。
- 最後一個段落是結論或行動呼籲。

全部使用繁體中文（台灣用語）。"""


def plan_outline(topic: str, keywords: list[str]) -> Outline:
    if config.LLM_MODE == "mock":
        return _mock_outline(topic, keywords)

    # 用 XML 標籤把使用者輸入包起來，模型比較不會把輸入內容誤當成指令
    user_prompt = (
        f"<topic>{topic}</topic>\n"
        f"<keywords>{'、'.join(keywords)}</keywords>\n\n"
        "第一個關鍵字是主關鍵字。請規劃這篇文章的大綱。"
    )
    raw = generate(SYSTEM_PROMPT, user_prompt, json_schema=OUTLINE_SCHEMA, max_tokens=8000)

    try:
        return Outline.model_validate_json(raw)
    except ValidationError as e:
        raise LLMError("大綱格式不正確，請重試") from e


def _mock_outline(topic: str, keywords: list[str]) -> Outline:
    time.sleep(1.5)  # 假裝在等模型，讓前端的進度條看得到變化
    main_kw = keywords[0]
    others = keywords[1:] or [main_kw]
    return Outline(
        title=f"{main_kw}完整指南：{topic}一次看懂",
        meta_description=f"想了解{main_kw}？這篇從基本概念、常見問題到實作步驟，帶你掌握{topic}的重點。",
        sections=[
            Section(heading=f"什麼是{main_kw}？", points=["基本定義", "為什麼現在很重要"]),
            Section(heading=f"{others[0]}的常見問題", points=["新手最常卡住的地方", "如何判斷做得好不好"]),
            Section(heading=f"三個步驟開始{topic}", points=["第一步：設定目標", "第二步：選工具", "第三步：追蹤成效"]),
            Section(heading="結論：現在就開始", points=["重點整理", "下一步行動"]),
        ],
    )
