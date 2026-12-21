"""Skill 1：大綱規劃（Outline Planner）

輸入：主題 + 關鍵字（+ 選填的品牌、行動呼籲、網路研究）
輸出：JSON 大綱（標題、網址代稱、摘要、段落）

有開「網路研究」的話，會先跑 web_researcher 上網找排名前面的文章，
再把研究摘要放進 prompt。研究和規劃分成兩次呼叫，因為網路搜尋的引用來源
不能和 Structured Outputs 同時使用。

怎麼讓輸出穩定是 JSON（三層保護）：
1. API 層：Structured Outputs，用 OUTLINE_SCHEMA 限制模型輸出的格式
2. Prompt 層：SYSTEM_PROMPT 說清楚每個欄位要寫什麼
3. 程式層：Outline.model_validate_json() 再驗證一次（slug 也會在這裡清理），不合格就報錯
"""

import time

from pydantic import ValidationError

from .. import config
from ..llm import LLMError, generate
from ..schemas import Outline, Section, TopicRequest
from . import user_context
from .web_researcher import research_topic

OUTLINE_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "description": "文章標題（會成為 H1）"},
        "slug": {"type": "string", "description": "英文網址代稱"},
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
    "required": ["title", "slug", "meta_description", "sections"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = """你是資深的 SEO 內容策略師，負責替繁體中文的行銷文章規劃大綱。

欄位規則：
- title：讓人想點的標題，必須包含主關鍵字（使用者給的第一個關鍵字），30 個字以內。
  標題的承諾要和段落對得上：如果標題寫「5 個步驟」「3 種方法」，sections 裡就要有對應數量、對應寫法的段落；對不上就不要在標題放數字。
- slug：文章網址用的英文代稱，3 到 6 個英文單字，全部小寫，用連字號連接（例如 ai-content-marketing-guide），要表達主題重點。
- meta_description：80 到 120 個字（不要超過 120 字）的摘要，自然帶入主關鍵字。
- sections：3 到 6 個段落，依讀者的閱讀邏輯排序（例如：問題 → 原因 → 解法 → 行動）。
  - heading：段落小標題，盡量自然地帶入其他關鍵字。
  - points：這個段落要寫的 2 到 4 個重點，每個重點一句話。
- 最後一個段落是結論和行動呼籲。

行銷設定（使用者有提供才適用）：
- <brand>：要推廣的品牌或產品。安排在「解法」相關的段落出現，當成讀者的選項之一，不要讓整篇變成廣告；points 裡不要編造它的功能、價格或優惠。
- <cta>：希望讀者採取的行動。最後一個段落的 points 要以這個行動收尾。
- 沒有提供的話，最後一段寫一般性的下一步建議即可。

網路研究（有提供 <research> 才適用）：
- 這是目前排名前面的文章的整理。大綱要涵蓋讀者預期會看到的子題。
- 至少安排一個段落，補上研究裡提到「其他文章沒寫好」的地方，做出差異。
- 不要照抄其他文章的標題或句子；研究裡的具體數字也不要寫進 points（文章沒有附來源，數字無法查證）。

全部使用繁體中文（台灣用語），slug 除外。"""


def plan_outline(req: TopicRequest) -> Outline:
    # 選填：先上網研究（mock 模式下 research_topic 也會回傳假資料）
    notes, references = research_topic(req) if req.research else ("", [])

    if config.LLM_MODE == "mock":
        outline = _mock_outline(req)
    else:
        user_prompt = user_context(req)
        if notes:
            user_prompt += f"\n<research>\n{notes}\n</research>"
        user_prompt += "\n\n第一個關鍵字是主關鍵字。請規劃這篇文章的大綱。"
        raw = generate(SYSTEM_PROMPT, user_prompt, json_schema=OUTLINE_SCHEMA, max_tokens=8000)
        try:
            outline = Outline.model_validate_json(raw)
        except ValidationError as e:
            raise LLMError("大綱格式不正確，請重試") from e

    # 研究摘要和來源由程式填進去（不是模型產生的），給前端顯示
    outline.research_notes = notes
    outline.references = references
    return outline


def _mock_outline(req: TopicRequest) -> Outline:
    time.sleep(1.5)  # 假裝在等模型，讓前端的進度條看得到變化
    main_kw = req.keywords[0]
    others = req.keywords[1:] or [main_kw]
    last_points = ["重點整理", req.cta or "下一步行動"]
    solution_points = ["第一步：設定目標", "第二步：選工具", "第三步：追蹤成效"]
    if req.brand:
        solution_points.append(f"可以考慮的選擇：{req.brand}")
    return Outline(
        title=f"【MOCK】{main_kw}完整指南：{req.topic}一次看懂",
        slug="mock-sample-article",
        meta_description=f"（mock 假資料）想了解{main_kw}？這篇從基本概念、常見問題到實作步驟，帶你掌握{req.topic}的重點。",
        sections=[
            Section(heading=f"什麼是{main_kw}？", points=["基本定義", "為什麼現在很重要"]),
            Section(heading=f"{others[0]}的常見問題", points=["新手最常卡住的地方", "如何判斷做得好不好"]),
            Section(heading=f"三個步驟開始{req.topic}", points=solution_points),
            Section(heading="結論：現在就開始", points=last_points),
        ],
    )
