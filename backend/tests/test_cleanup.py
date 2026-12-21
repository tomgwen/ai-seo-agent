"""模型的輸出就算符合 JSON schema，內容還是要檢查：去重複、限制長度、確認來源是真的。"""

from app.skills.keyword_suggester import _clean as clean_keywords
from app.skills.topic_planner import _clean as clean_ideas
from app.skills.web_researcher import _plain_text


def test_keyword_suggestions_drop_blanks_duplicates_and_existing():
    suggestions = [" 咖啡豆推薦 ", "咖啡豆推薦", "", "咖啡豆", 123, "手沖咖啡"]
    assert clean_keywords(suggestions, existing=["咖啡豆"]) == ["咖啡豆推薦", "手沖咖啡"]


def test_keyword_suggestions_are_capped_at_eight():
    assert len(clean_keywords([f"k{i}" for i in range(20)], existing=[])) == 8


def idea(**overrides):
    base = {"topic": "主題", "keywords": ["k"], "brand": "", "cta": "", "reason": "r", "source": "faq.md"}
    return {**base, **overrides}


def test_topic_idea_with_unknown_source_file_hides_the_source():
    [result] = clean_ideas([idea(source="made-up.md")], ["faq.md"], [])
    assert result.source == ""  # 模型寫了不存在的檔名，就不顯示，避免出現假的來源


def test_topic_ideas_skip_duplicates_existing_posts_and_missing_keywords():
    raw = [
        idea(topic="A"),
        idea(topic="A"),  # 重複
        idea(topic="已經寫過"),  # WordPress 上已經有
        idea(topic="B", keywords=["  ", ""]),  # 沒有關鍵字
        "not a dict",
        idea(topic="C"),
    ]
    result = clean_ideas(raw, ["faq.md"], existing=["已經寫過"])
    assert [i.topic for i in result] == ["A", "C"]


def test_topic_idea_fields_fit_the_form_limits():
    [result] = clean_ideas(
        [idea(keywords=["k1", "k1", "k2", "k3", "k4", "k5", "k6"], brand="x" * 150, cta="y" * 250)],
        ["faq.md"],
        [],
    )
    assert result.keywords == ["k1", "k2", "k3", "k4", "k5"]  # 去重複、最多 5 個
    assert len(result.brand) == 100  # 跟表單欄位的長度上限一致
    assert len(result.cta) == 200


def test_topic_ideas_are_capped_at_five():
    raw = [idea(topic=f"主題{i}") for i in range(8)]
    assert len(clean_ideas(raw, ["faq.md"], [])) == 5


def test_research_notes_markdown_is_removed():
    text = "## 讀者想知道\n**保存方法**很重要\n- 2 * 3 不是粗體"
    assert _plain_text(text) == "讀者想知道\n保存方法很重要\n- 2 * 3 不是粗體"
