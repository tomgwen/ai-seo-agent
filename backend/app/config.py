"""讀取 backend/.env 的設定。

所有金鑰（Claude、WordPress）只存在後端，前端拿不到。
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# backend/.env（這個檔案在 backend/app/ 底下，所以往上兩層）
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# "mock"：不呼叫 Claude，回傳假資料（開發前端、Demo 備案用）
# "claude"：真的呼叫 Claude API
LLM_MODE = os.getenv("LLM_MODE", "mock").strip().lower()
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5").strip()

WP_BASE_URL = os.getenv("WP_BASE_URL", "http://localhost:8080").strip().rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME", "").strip()
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD", "").strip()

# 允許哪些前端網址呼叫這個後端（CORS），多個用逗號分開
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]
