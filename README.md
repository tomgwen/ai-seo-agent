# AI SEO 文章 Agent

輸入行銷主題和關鍵字，後端用 **2 階段 AI Skill Pipeline** 自動完成「大綱規劃 → HTML 內文撰寫」，前端即時顯示進度與預覽，最後一鍵發布到本機 WordPress（草稿）。

其他功能：
- **自動選題**：不用輸入，AI 讀公司資料夾（`backend/materials/`）和 WordPress 上已有的文章，提出選題讓你挑；點一個就自動填好表單
- **推薦相關關鍵字**：輸入主題後按一下，AI 推薦延伸關鍵字（沒有真實搜尋量數據）
- **網路研究**（選填）：Step 1 先上網搜尋排名前面的文章，找出差異化的機會再規劃大綱，並列出參考來源
- **行銷設定**（選填）：要推廣的品牌和行動呼籲（CTA），AI 會自然地放進文章
- 發布時連同英文網址代稱（slug）和摘要一起寫進 WordPress

- 前端：React 19 + Vite + Tailwind CSS
- 後端：Python FastAPI
- LLM：Claude（`claude-opus-5-5`，可用環境變數切換）
- WordPress：Docker Compose，用「應用程式密碼」驗證

架構、狀態機、Prompt 設計說明：[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

## 需求

- Python 3.11 以上
- Node.js 20.19 以上，或 22.12 以上（Vite 8 的要求）
- Docker Desktop（或用 [Local](https://localwp.com/) 架 WordPress）
- Claude API 憑證（不想花費的話可以先用 mock 模式）

## 本機啟動

### 1. 架 WordPress

```bash
docker compose up -d
```

1. 打開 http://localhost:8080，照畫面完成 WordPress 安裝並建立管理員帳號。
2. 後台 → **使用者 → 個人資料** → 最下面的 **應用程式密碼**，輸入名稱（例如 `seo-agent`）後產生密碼，先複製起來。

> `docker-compose.yml` 已設定 `WP_ENVIRONMENT_TYPE=local`。WordPress 預設只在 HTTPS 下開放應用程式密碼，少了這個設定，本機 HTTP 環境的後台不會出現這個選項。

### 2. 啟動後端（http://localhost:8000）

Windows（PowerShell）：

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

macOS / Linux：

```bash
cd backend
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
```

> 這裡直接用虛擬環境裡的 `python`，不需要先「啟用」虛擬環境。Windows 預設會擋下 `Activate.ps1` 這類 PowerShell 腳本，這樣寫就不會遇到。

編輯 `backend/.env`：

| 變數 | 說明 |
|---|---|
| `LLM_MODE` | `mock`（假資料，不花錢）或 `claude`（真的呼叫 Claude） |
| `ANTHROPIC_MODEL` | 預設 `claude-opus-5-5` |
| `ANTHROPIC_API_KEY` | 用 API key 時才填（見下方「Claude 憑證」） |
| `WP_BASE_URL` | 預設 `http://localhost:8080` |
| `WP_USERNAME` | WordPress 管理員帳號 |
| `WP_APP_PASSWORD` | 第 1 步產生的應用程式密碼 |
| `CORS_ORIGINS` | 允許的前端網址，預設 `http://localhost:5173` |
| `MATERIALS_DIR` | 自動選題要讀的公司資料夾，預設 `backend/materials`（虛構的範例資料） |

啟動（在 `backend/` 資料夾裡）：

```bash
# Windows
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
# macOS / Linux
.venv/bin/python -m uvicorn app.main:app --reload --port 8000
```

API 測試頁：http://localhost:8000/docs

### 3. 啟動前端（http://localhost:5173）

```bash
cd frontend
npm install
npm run dev
```

打開 http://localhost:5173 就可以使用。

## 執行測試

測試不會呼叫 Claude，也不會連到 WordPress，所以不花錢、不用網路。

前端（狀態機、計時）：

```bash
cd frontend
npm test
```

後端（輸入驗證、HTML 清洗、WordPress 錯誤處理、自動選題、API）：

```bash
cd backend
# Windows
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
# macOS / Linux
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

## Claude 憑證

二選一：

- **`ant auth login`**（Anthropic CLI，用瀏覽器登入 Claude Console，不需要建立 key）。Windows 沒有官方安裝程式，要用 WSL、`go install`，或從 [GitHub Releases](https://github.com/anthropics/anthropic-cli/releases) 下載。
- **API key**：在 [Claude Console](https://platform.claude.com/) 建立 key，填到 `backend/.env` 的 `ANTHROPIC_API_KEY`。

API 用量是向 Console 的組織計費，跟 claude.ai 的訂閱分開。

費用參考（`claude-opus-5-5`，實測）：一篇文章約 0.1 美元；自動選題一次約 0.03 美元；勾選「網路研究」的話約 0.45 美元（搜尋結果會占用大量 token，每次搜尋另計 0.01 美元）。網路搜尋在 Console 預設是開啟的；如果組織管理員關掉了，勾選網路研究會顯示錯誤訊息。

## 專案結構

```
backend/app/
  main.py                    API 路由、CORS、錯誤轉換
  llm.py                     呼叫 Claude 的共用函式
  skills/outline_planner.py  Step 1：大綱規劃（Structured Outputs 輸出 JSON）
  skills/content_writer.py   Step 2：內文生成（HTML + nh3 白名單清洗）
  skills/web_researcher.py   Step 1 的選項：用網路搜尋工具研究排名前面的文章
  skills/keyword_suggester.py 輔助：推薦相關關鍵字
  skills/topic_planner.py    輔助：自動選題
  materials.py               讀公司資料夾（自動選題用）
  wordpress.py               發布草稿、讀已有文章標題
backend/materials/           公司資料（範例：虛構的咖啡烘焙所，換成你的資料就會依你的資料選題）
frontend/src/
  App.jsx                    流程控制：依序呼叫兩個 API
  state/pipelineReducer.js   狀態機（idle → outlining → writing → ready → publishing → published）
  api.js                     fetch 包裝與錯誤處理
  components/                表單、進度條、文章預覽
```

## 錯誤處理

- 主題或關鍵字空白：前端擋下並顯示提示
- 後端沒開、Claude 或 WordPress 出錯：Toast 顯示原因，頁面不會壞掉
- 發布失敗時文章會保留，修正設定後可以直接再按一次發布
