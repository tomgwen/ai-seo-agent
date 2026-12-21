"""API 的輸入／輸出格式。

FastAPI 會用這些 Pydantic 模型自動驗證 request：格式不對就直接回 422，
不會進到我們的程式。
"""

import re

from pydantic import BaseModel, Field, field_validator


class TopicRequest(BaseModel):
    """Step 1 的輸入：主題 + 關鍵字，以及選填的行銷設定。"""

    topic: str = Field(min_length=1, max_length=200)
    keywords: list[str] = Field(min_length=1, max_length=10)
    brand: str = Field(default="", max_length=100)  # 選填：要推廣的品牌／產品
    cta: str = Field(default="", max_length=200)  # 選填：希望讀者採取的行動
    research: bool = False  # 選填：Step 1 先上網研究排名前面的文章

    @field_validator("topic")
    @classmethod
    def topic_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("主題不能空白")
        return value

    @field_validator("keywords")
    @classmethod
    def clean_keywords(cls, value: list[str]) -> list[str]:
        # 去掉空白、去掉重複，但保留原本的順序（第一個是主關鍵字）
        cleaned = list(dict.fromkeys(k.strip() for k in value if k.strip()))
        if not cleaned:
            raise ValueError("至少要有一個關鍵字")
        return cleaned

    @field_validator("brand", "cta")
    @classmethod
    def strip_optional(cls, value: str) -> str:
        return value.strip()


class Section(BaseModel):
    heading: str
    points: list[str]


class Reference(BaseModel):
    """網路研究時參考的文章（來自搜尋結果，不是模型自己寫的）。"""

    title: str
    url: str


class Outline(BaseModel):
    """Step 1 的輸出 = Step 2 的輸入。"""

    title: str
    slug: str
    meta_description: str
    sections: list[Section] = Field(min_length=1)
    # 下面兩個不是模型產生的，是有開網路研究時由程式填進去，給前端顯示用
    research_notes: str = ""
    references: list[Reference] = []

    @field_validator("slug")
    @classmethod
    def clean_slug(cls, value: str) -> str:
        # 只留小寫英文、數字和連字號，避免網址出現空白或中文編碼
        value = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
        return value[:80].rstrip("-") or "article"


class KeywordRequest(BaseModel):
    """推薦關鍵字的輸入：主題 + 已經有的關鍵字（避免重複推薦）。"""

    topic: str = Field(min_length=1, max_length=200)
    keywords: list[str] = Field(default=[], max_length=10)

    @field_validator("topic")
    @classmethod
    def topic_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("主題不能空白")
        return value


class KeywordSuggestions(BaseModel):
    suggestions: list[str]


class TopicIdea(BaseModel):
    """自動選題的一個選項。使用者選了之後，前端把這些欄位直接填進表單。"""

    topic: str
    keywords: list[str]
    brand: str = ""  # 資料裡的產品或公司名稱，不適合推廣就是空字串
    cta: str = ""  # 資料裡實際有提供的行動，沒有就是空字串
    reason: str  # 為什麼值得寫：寫給誰看、他們為什麼會搜尋
    source: str = ""  # 主要根據哪個資料檔（一定是真的存在的檔名，對不上就是空字串）


class TopicPlan(BaseModel):
    """自動選題的結果，連同這次讀了哪些資料，讓使用者知道選題是怎麼來的。"""

    ideas: list[TopicIdea]
    materials: list[str]  # 讀了哪些公司資料檔
    existing_posts: int  # WordPress 上已經有幾篇文章（選題會避開）
    warnings: list[str] = []  # 沒讀到 WordPress 這類不影響選題、但要讓使用者知道的事


class ArticleRequest(TopicRequest):
    """Step 2 的輸入：前端把 Step 1 拿到的大綱放進 payload 送回來（不用資料庫）。"""

    outline: Outline


class Article(BaseModel):
    """Step 2 的輸出，也是發布時要送的內容。"""

    title: str
    slug: str
    meta_description: str
    html: str


class PublishRequest(BaseModel):
    title: str = Field(min_length=1)
    slug: str = ""
    meta_description: str = ""
    html: str = Field(min_length=1)


class PublishResult(BaseModel):
    id: int
    status: str
    link: str
    edit_link: str
