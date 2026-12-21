"""讀公司資料夾：只讀該讀的檔案、太長會截掉、讀不到要說清楚。"""

import os

import pytest

from app import config, materials
from app.materials import MaterialsError, load_materials


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MATERIALS_DIR", tmp_path.resolve())
    return tmp_path


def test_reads_only_md_and_txt_in_the_top_folder(folder):
    (folder / "b.md").write_text("產品", encoding="utf-8")
    (folder / "a.txt").write_text("公司", encoding="utf-8")
    (folder / "data.csv").write_text("不讀", encoding="utf-8")
    (folder / ".hidden.md").write_text("不讀", encoding="utf-8")
    (folder / "empty.md").write_text("   ", encoding="utf-8")
    (folder / "sub").mkdir()
    (folder / "sub" / "inner.md").write_text("不讀子資料夾", encoding="utf-8")

    result = load_materials()
    assert [(m.name, m.text) for m in result] == [("a.txt", "公司"), ("b.md", "產品")]


def test_long_files_are_truncated(folder, monkeypatch):
    monkeypatch.setattr(materials, "MAX_CHARS_PER_FILE", 5)
    (folder / "long.md").write_text("一二三四五六七", encoding="utf-8")

    [m] = load_materials()
    assert m.text == "一二三四五"
    assert m.truncated is True


def test_total_size_is_capped(folder, monkeypatch):
    monkeypatch.setattr(materials, "MAX_TOTAL_CHARS", 8)
    for name in ["a.md", "b.md", "c.md"]:
        (folder / name).write_text("12345", encoding="utf-8")

    result = load_materials()
    assert [m.text for m in result] == ["12345", "123"]  # 第三個檔案已經沒有額度了
    assert result[1].truncated is True


def test_missing_folder_raises(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "MATERIALS_DIR", tmp_path / "not-here")
    with pytest.raises(MaterialsError, match="找不到公司資料夾"):
        load_materials()


def test_folder_without_text_files_raises(folder):
    (folder / "image.png").write_bytes(b"\x89PNG")
    with pytest.raises(MaterialsError, match="沒有 .md 或 .txt"):
        load_materials()


def test_symlink_to_outside_file_is_ignored(folder, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside") / "secret.md"
    outside.write_text("資料夾外面的檔案", encoding="utf-8")
    (folder / "ok.md").write_text("公司", encoding="utf-8")
    try:
        os.symlink(outside, folder / "link.md")
    except OSError:
        pytest.skip("這台電腦不允許建立捷徑（Windows 要開發人員模式或系統管理員權限）")

    assert [m.name for m in load_materials()] == ["ok.md"]
