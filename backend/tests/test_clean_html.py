"""Step 2 的 HTML 清洗：只留白名單標籤，擋掉 XSS。"""

import pytest

from app.llm import LLMError
from app.skills.content_writer import clean_html


def test_allowed_tags_are_kept():
    html = "<h1>標題</h1><h2>段落</h2><p>內文<strong>重點</strong></p><ul><li>項目</li></ul>"
    assert clean_html(html) == html


def test_script_is_removed_with_its_content():
    html = clean_html("<h2>a</h2><p>b</p><script>alert('xss')</script>")
    assert "script" not in html
    assert "alert" not in html


def test_attributes_are_removed():
    html = clean_html('<h2 onclick="steal()">a</h2><p style="color:red">b</p>')
    assert html == "<h2>a</h2><p>b</p>"


def test_disallowed_tags_are_removed_but_text_is_kept():
    html = clean_html('<h2>a</h2><p>看<a href="https://evil.test">這裡</a><img src=x onerror="steal()"></p>')
    assert html == "<h2>a</h2><p>看這裡</p>"


def test_markdown_code_fence_is_removed():
    html = clean_html("```html\n<h2>a</h2><p>b</p>\n```")
    assert html == "<h2>a</h2><p>b</p>"


@pytest.mark.parametrize("raw", ["<p>只有段落</p>", "<h2>只有標題</h2>", "純文字"])
def test_missing_structure_raises(raw):
    with pytest.raises(LLMError):
        clean_html(raw)
