"""輔助 Skill：網路研究（Step 1 開啟「網路研究」時才會跑）

輸入：主題 + 關鍵字
輸出：研究摘要（純文字）+ 參考來源（標題、網址）

做法：用 Claude 內建的網路搜尋工具，找目前排名前面的文章，
整理出「大家都寫了什麼、還缺什麼」，交給大綱規劃參考。
"""

import re
import time

from .. import config
from ..llm import research
from ..schemas import Reference, TopicRequest

MAX_SEARCHES = 3  # 每次最多搜尋 3 次：每次搜尋 0.01 美元，搜尋結果也會占 token

SYSTEM_PROMPT = f"""你是 SEO 內容研究員。用 web_search 搜尋使用者的主題和主關鍵字，
找出台灣目前排名前面的繁體中文文章，整理一份給「大綱規劃」參考的研究摘要。

摘要包含四個部分，每部分 2 到 4 點：
1. 讀者預期會看到的子題：排名前面的文章普遍都寫了什麼
2. 常見的切入角度和標題寫法
3. 差異化的機會：這些文章沒寫到、或寫得不夠好的地方
4. 讀者常問的相關問題

規則：
- 最多搜尋 {MAX_SEARCHES} 次，搜到足夠的資訊就停。
- 用自己的話歸納，不要照抄原文的句子或標題。
- 用繁體中文條列，全部 500 字以內，只輸出摘要本身。
- 不要用 Markdown 符號（例如 **、#），前端會直接顯示純文字。"""


def research_topic(req: TopicRequest) -> tuple[str, list[Reference]]:
    if config.LLM_MODE == "mock":
        return _mock_research(req)

    user_prompt = (
        f"<topic>{req.topic}</topic>\n"
        f"<keywords>{'、'.join(req.keywords)}</keywords>\n\n"
        "第一個關鍵字是主關鍵字。請搜尋並整理研究摘要。"
    )
    notes, sources = research(SYSTEM_PROMPT, user_prompt, max_searches=MAX_SEARCHES)
    return _plain_text(notes), [Reference(**s) for s in sources]


def _plain_text(text: str) -> str:
    # 保險起見：模型偶爾還是會用 **粗體** 或 # 標題，前端是純文字顯示，把符號拿掉
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"^#+\s*", "", text, flags=re.M)
    return text.strip()


def _mock_research(req: TopicRequest) -> tuple[str, list[Reference]]:
    time.sleep(1.0)
    notes = (
        "（mock 假資料，沒有真的上網搜尋）\n"
        f"1. 讀者預期會看到的子題：{req.keywords[0]}的基本介紹、常見問題\n"
        "2. 常見的切入角度：新手指南、懶人包\n"
        "3. 差異化的機會：多數文章缺少實際操作步驟\n"
        "4. 讀者常問的相關問題：要花多少錢？要注意什麼？"
    )
    refs = [
        Reference(title="（mock）參考文章一", url="https://example.com/mock-1"),
        Reference(title="（mock）參考文章二", url="https://example.com/mock-2"),
    ]
    return notes, refs
