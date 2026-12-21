"""FastAPI 入口：定義 API 路由、CORS、錯誤轉換。

啟動：在 backend/ 底下執行  uvicorn app.main:app --reload --port 8000
測試頁：http://localhost:8000/docs
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import config
from .llm import LLMError
from .materials import MaterialsError
from .schemas import (
    Article,
    ArticleRequest,
    KeywordRequest,
    KeywordSuggestions,
    Outline,
    PublishRequest,
    PublishResult,
    TopicPlan,
    TopicRequest,
)
from .skills.content_writer import write_article
from .skills.keyword_suggester import suggest_keywords
from .skills.outline_planner import plan_outline
from .skills.topic_planner import suggest_topics
from .wordpress import WordPressError, publish_draft

app = FastAPI(title="AI SEO Article Agent")

# 前端（:5173）和後端（:8000）port 不同 = 跨來源，瀏覽器會擋，
# 所以要明確告訴瀏覽器：允許這個前端網址呼叫我
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


# 上游服務（Claude、WordPress）出錯時，統一轉成 502 + {"detail": 中文訊息}，
# 前端只要讀 detail 就能顯示在 Toast
@app.exception_handler(LLMError)
async def handle_llm_error(request: Request, exc: LLMError):
    return JSONResponse(status_code=502, content={"detail": str(exc)})


@app.exception_handler(WordPressError)
async def handle_wordpress_error(request: Request, exc: WordPressError):
    return JSONResponse(status_code=502, content={"detail": str(exc)})


# 公司資料夾讀不到是後端設定的問題（不是上游服務），所以回 500
@app.exception_handler(MaterialsError)
async def handle_materials_error(request: Request, exc: MaterialsError):
    return JSONResponse(status_code=500, content={"detail": str(exc)})


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "llm_mode": config.LLM_MODE,
        "model": None if config.LLM_MODE == "mock" else config.ANTHROPIC_MODEL,
    }


# 用一般的 def（不是 async def）：FastAPI 會把它丟到 thread pool 執行，
# 等 Claude 回應時不會卡住其他請求
@app.post("/api/topics", response_model=TopicPlan)
def plan_topics():
    """輔助功能：自動選題（讀公司資料夾 + WordPress 已有文章，提出選題讓使用者挑）。
    不收任何輸入：資料夾位置寫在後端設定裡，前端不能指定。
    """
    return suggest_topics()


@app.post("/api/keywords", response_model=KeywordSuggestions)
def recommend_keywords(req: KeywordRequest):
    """輔助功能：根據主題推薦相關關鍵字（不在兩步 Pipeline 裡，按按鈕才會呼叫）"""
    return {"suggestions": suggest_keywords(req)}


@app.post("/api/outline", response_model=Outline)
def create_outline(req: TopicRequest):
    """Step 1：大綱規劃（research=true 時會先上網研究）"""
    return plan_outline(req)


@app.post("/api/article", response_model=Article)
def create_article(req: ArticleRequest):
    """Step 2：內文生成（大綱由前端放在 request body 送回來）"""
    return write_article(req)


@app.post("/api/publish", response_model=PublishResult)
def publish(req: PublishRequest):
    """Task 3：發布到 WordPress（草稿），連同網址代稱和摘要"""
    return publish_draft(req.title, req.html, slug=req.slug, excerpt=req.meta_description)
