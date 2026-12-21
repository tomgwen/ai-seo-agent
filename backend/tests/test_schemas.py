"""輸入格式驗證：格式不對的 request 不會進到我們的程式（FastAPI 會回 422）。"""

import pytest
from pydantic import ValidationError

from app.schemas import KeywordRequest, Outline, TopicRequest


def test_topic_and_keywords_are_cleaned():
    req = TopicRequest(topic="  咖啡豆保存  ", keywords=[" 咖啡豆 ", "保存", "咖啡豆", "  "])
    assert req.topic == "咖啡豆保存"
    # 去空白、去重複，但保留順序（第一個是主關鍵字）
    assert req.keywords == ["咖啡豆", "保存"]


def test_optional_marketing_fields_default_to_empty_and_are_stripped():
    req = TopicRequest(topic="t", keywords=["k"], brand="  示範咖啡  ")
    assert req.brand == "示範咖啡"
    assert req.cta == ""
    assert req.research is False


@pytest.mark.parametrize(
    "data",
    [
        {"topic": "   ", "keywords": ["k"]},  # 主題空白
        {"topic": "t", "keywords": []},  # 沒有關鍵字
        {"topic": "t", "keywords": ["  ", ""]},  # 關鍵字都是空白
        {"topic": "t", "keywords": ["k"] * 11},  # 超過 10 個
        {"topic": "t", "keywords": ["k"], "brand": "x" * 101},  # 品牌太長
    ],
)
def test_invalid_topic_request_is_rejected(data):
    with pytest.raises(ValidationError):
        TopicRequest(**data)


def test_keyword_request_rejects_blank_topic():
    with pytest.raises(ValidationError):
        KeywordRequest(topic="  ")


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("Puppy Care Guide", "puppy-care-guide"),
        (" Puppy Care: 18 Pups!! ", "puppy-care-18-pups"),
        ("coffee--beans__storage", "coffee-beans-storage"),
        ("小狗", "article"),  # 沒有英數字就給預設值
        ("a" * 100, "a" * 80),  # 最長 80 字
    ],
)
def test_outline_slug_is_url_safe(raw, expected):
    outline = Outline(title="t", slug=raw, meta_description="m", sections=[{"heading": "h", "points": ["p"]}])
    assert outline.slug == expected


def test_outline_needs_at_least_one_section():
    with pytest.raises(ValidationError):
        Outline(title="t", slug="s", meta_description="m", sections=[])
