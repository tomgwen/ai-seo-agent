"""FastAPI 入口：定義 API 路由、CORS、錯誤轉換。

啟動：在 backend/ 底下執行  uvicorn app.main:app --reload --port 8000
測試頁：http://localhost:8000/docs
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import config
from .llm import LLMError
from .schemas import Article, ArticleRequest, Outline, PublishRequest, PublishResult, TopicRequest
from .skills.content_writer import write_article
from .skills.outline_planner import plan_outline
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


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "llm_mode": config.LLM_MODE,
        "model": None if config.LLM_MODE == "mock" else config.ANTHROPIC_MODEL,
    }


# 用一般的 def（不是 async def）：FastAPI 會把它丟到 thread pool 執行，
# 等 Claude 回應時不會卡住其他請求
@app.post("/api/outline", response_model=Outline)
def create_outline(req: TopicRequest):
    """Step 1：大綱規劃"""
    return plan_outline(req.topic, req.keywords)


@app.post("/api/article", response_model=Article)
def create_article(req: ArticleRequest):
    """Step 2：內文生成（大綱由前端放在 request body 送回來）"""
    return write_article(req.topic, req.keywords, req.outline)


@app.post("/api/publish", response_model=PublishResult)
def publish(req: PublishRequest):
    """Task 3：發布到 WordPress（草稿）"""
    return publish_draft(req.title, req.html)
