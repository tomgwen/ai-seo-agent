"""API 的輸入／輸出格式。

FastAPI 會用這些 Pydantic 模型自動驗證 request：格式不對就直接回 422，
不會進到我們的程式。
"""

from pydantic import BaseModel, Field, field_validator


class TopicRequest(BaseModel):
    """Step 1 的輸入：主題 + 關鍵字。"""

    topic: str = Field(min_length=1, max_length=200)
    keywords: list[str] = Field(min_length=1, max_length=10)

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


class Section(BaseModel):
    heading: str
    points: list[str]


class Outline(BaseModel):
    """Step 1 的輸出 = Step 2 的輸入。"""

    title: str
    meta_description: str
    sections: list[Section] = Field(min_length=1)


class ArticleRequest(TopicRequest):
    """Step 2 的輸入：前端把 Step 1 拿到的大綱放進 payload 送回來（不用資料庫）。"""

    outline: Outline


class Article(BaseModel):
    title: str
    html: str


class PublishRequest(BaseModel):
    title: str = Field(min_length=1)
    html: str = Field(min_length=1)


class PublishResult(BaseModel):
    id: int
    status: str
    link: str
    edit_link: str
