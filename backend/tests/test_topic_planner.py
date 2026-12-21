"""自動選題：資料怎麼組成 prompt、WordPress 讀不到時怎麼處理、模型的輸出怎麼檢查。"""

import json

import pytest

from app import config
from app.llm import LLMError
from app.skills import topic_planner
from app.skills.topic_planner import suggest_topics
from tests.conftest import FakeResponse

POSTS = FakeResponse(200, [{"title": {"rendered": "咖啡豆怎麼保存"}}])


@pytest.fixture
def materials_folder(tmp_path, monkeypatch):
    (tmp_path / "faq.md").write_text("咖啡豆要密封保存。", encoding="utf-8")
    (tmp_path / "products.md").write_text("耶加雪菲、曼特寧。", encoding="utf-8")
    monkeypatch.setattr(config, "MATERIALS_DIR", tmp_path.resolve())
    return tmp_path


@pytest.fixture
def fake_claude(monkeypatch):
    """假裝是 Claude：記錄收到的 prompt，回傳指定的文字。"""
    monkeypatch.setattr(config, "LLM_MODE", "claude")
    received = {}

    def install(reply: str):
        def fake_generate(system, user, **kwargs):
            received.update(system=system, user=user, **kwargs)
            return reply

        monkeypatch.setattr(topic_planner, "generate", fake_generate)
        return received

    return install


def test_prompt_contains_materials_and_existing_posts(materials_folder, fake_wordpress, fake_claude):
    fake_wordpress(POSTS)
    reply = {"ideas": [{"topic": "淺焙深焙差在哪", "keywords": ["烘焙度"], "brand": "", "cta": "", "reason": "r", "source": "products.md"}]}
    received = fake_claude(json.dumps(reply, ensure_ascii=False))

    plan = suggest_topics()

    assert '<file name="faq.md">\n咖啡豆要密封保存。\n</file>' in received["user"]
    assert "- 咖啡豆怎麼保存" in received["user"]  # 已有的文章標題也給模型看，避免重複
    assert received["json_schema"] == topic_planner.TOPIC_SCHEMA  # 用 Structured Outputs
    assert plan.materials == ["faq.md", "products.md"]
    assert plan.existing_posts == 1
    assert plan.ideas[0].source == "products.md"
    assert plan.warnings == []


def test_broken_json_from_model_raises(materials_folder, fake_wordpress, fake_claude):
    fake_wordpress(POSTS)
    fake_claude("這不是 JSON")
    with pytest.raises(LLMError, match="格式不正確"):
        suggest_topics()


def test_wordpress_down_is_only_a_warning(materials_folder, fake_wordpress):
    import requests

    fake_wordpress(error=requests.ConnectionError())
    plan = suggest_topics()

    assert len(plan.ideas) > 0  # 選題照樣出
    assert plan.existing_posts == 0
    assert "沒讀到 WordPress" in plan.warnings[0]


def test_truncated_materials_are_reported(materials_folder, fake_wordpress, monkeypatch):
    monkeypatch.setattr("app.materials.MAX_CHARS_PER_FILE", 3)
    fake_wordpress(POSTS)
    plan = suggest_topics()
    assert any("只讀了前面一部分" in w for w in plan.warnings)
