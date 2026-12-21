"""讀取 backend/.env 的設定。

所有金鑰（Claude、WordPress）只存在後端，前端拿不到。
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# backend/.env（這個檔案在 backend/app/ 底下，所以往上兩層）
BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

# "mock"：不呼叫 Claude，回傳假資料（開發前端、Demo 備案用）
# "claude"：真的呼叫 Claude API
LLM_MODE = os.getenv("LLM_MODE", "mock").strip().lower()
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5").strip()

WP_BASE_URL = os.getenv("WP_BASE_URL", "http://localhost:8080").strip().rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME", "").strip()
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD", "").strip()

# 自動選題要讀的公司資料夾（公司介紹、產品說明、常見問題等 .md / .txt）。
# 路徑只能在這裡設定，前端不能指定，避免有人透過 API 讀到電腦裡的其他檔案。
# 相對路徑從 backend/ 算起；沒設定就用 backend/materials（裡面是虛構的範例資料）。
MATERIALS_DIR = (BACKEND_DIR / (os.getenv("MATERIALS_DIR", "").strip() or "materials")).resolve()

# 允許哪些前端網址呼叫這個後端（CORS），多個用逗號分開
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]
