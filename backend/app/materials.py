"""自動選題的資料來源之一：讀公司資料夾裡的文字檔。

只讀 config.MATERIALS_DIR 這一個資料夾（不往子資料夾找），只讀 .md 和 .txt。
資料夾位置寫在後端設定裡，前端不能指定，所以 API 沒辦法被拿來讀電腦裡的其他檔案。
"""

from dataclasses import dataclass

from . import config

ALLOWED_SUFFIXES = {".md", ".txt"}
# 送給模型的字數上限：資料太多會變貴、變慢，模型也比較抓不到重點
MAX_CHARS_PER_FILE = 6000
MAX_TOTAL_CHARS = 20000


class MaterialsError(Exception):
    """讀不到公司資料。訊息是給使用者看的中文，main.py 會轉成 500 回給前端。"""


@dataclass
class Material:
    name: str  # 檔名，例如 faq.md
    text: str
    truncated: bool  # 太長被截掉了


def load_materials() -> list[Material]:
    folder = config.MATERIALS_DIR
    if not folder.is_dir():
        raise MaterialsError(f"找不到公司資料夾（{folder}），請確認 backend/.env 的 MATERIALS_DIR")

    materials: list[Material] = []
    total = 0
    for path in sorted(folder.iterdir()):
        if path.name.startswith(".") or path.suffix.lower() not in ALLOWED_SUFFIXES or not path.is_file():
            continue
        # 擋掉捷徑（symlink）：資料夾裡的檔案實際上要在資料夾裡面
        if not path.resolve().is_relative_to(folder):
            continue

        text = path.read_text(encoding="utf-8", errors="replace").strip()
        if not text:
            continue

        room = min(MAX_CHARS_PER_FILE, MAX_TOTAL_CHARS - total)
        if room <= 0:
            break
        materials.append(Material(name=path.name, text=text[:room], truncated=len(text) > room))
        total += min(len(text), room)

    if not materials:
        raise MaterialsError(f"公司資料夾（{folder}）裡沒有 .md 或 .txt 檔案")
    return materials
