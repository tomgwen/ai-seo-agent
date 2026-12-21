# 架構規劃：AI SEO 文章 Agent 自動化發布系統

## 1. 系統總覽

```mermaid
flowchart LR
    U[使用者] --> FE["React SPA<br/>Vite · :5173"]
    FE -- "POST /api/outline<br/>POST /api/article<br/>POST /api/publish" --> BE["FastAPI 後端<br/>:8000"]
    BE -- "Step 1 / Step 2" --> LLM["Claude API<br/>claude-opus-5-5"]
    BE -- "REST API + Application Password" --> WP["WordPress<br/>Docker · :8080"]
```

**三個原則**

1. **前端只跟自己的後端說話**：Claude API key 和 WordPress 密碼都只放在後端 `.env`，瀏覽器看不到。
2. **不用資料庫**：Step 1 的大綱由前端暫存在 state，再放進 Step 2 的 request body 送回後端（題目說的「走 Request Payload」）。
3. **每個 Skill 是一個獨立函式**：`plan_outline()`、`write_article()`，各自管自己的 prompt、呼叫、驗證，之後要加 Step 3（例如 SEO 檢查）只要多寫一個 skill。

## 2. 技術選擇

| 層 | 選擇 | 為什麼 |
|---|---|---|
| 前端 | React 19 + Vite（JavaScript） | 題目限定 React；Vite 啟動快、設定少。不用 Next.js，因為不需要 SSR，SPA 就夠。 |
| 樣式 | Tailwind CSS | 題目允許；排版快。 |
| 通知 | sonner（Toast 套件） | Task 4 要用 Toast 顯示錯誤。 |
| 後端 | Python FastAPI | 我最熟 Python；FastAPI 用 Pydantic 自動驗證 request，自帶 `/docs` 測試頁。 |
| LLM | Claude（`claude-opus-5-5`） | 支援 **Structured Outputs**，可以用 JSON Schema 強制 Step 1 輸出合法 JSON。模型用環境變數 `ANTHROPIC_MODEL` 切換。 |
| HTML 清洗 | nh3 | 只保留白名單標籤，擋掉 `<script>` 這類 XSS。 |
| WordPress | Docker Compose（WordPress + MySQL） | 一行指令就能架起來，設定檔放 repo，別人也能重現。 |

## 3. 一次完整流程

```mermaid
sequenceDiagram
    actor User as 使用者
    participant FE as React
    participant BE as FastAPI
    participant C as Claude
    participant WP as WordPress

    User->>FE: 輸入主題、關鍵字，按「生成」
    Note over FE: status = outlining
    FE->>BE: POST /api/outline {topic, keywords}
    BE->>C: Step 1 prompt + JSON Schema
    C-->>BE: 大綱 JSON
    BE-->>FE: outline
    Note over FE: status = writing（把 outline 存進 state）
    FE->>BE: POST /api/article {topic, keywords, outline}
    BE->>C: Step 2 prompt（附上大綱）
    C-->>BE: HTML 文章
    Note over BE: 去掉 ``` 圍欄、nh3 清洗
    BE-->>FE: {title, html}
    Note over FE: status = ready，顯示預覽
    User->>FE: 按「發布到 WordPress」
    Note over FE: status = publishing
    FE->>BE: POST /api/publish {title, html}
    BE->>WP: POST /wp/v2/posts（Basic Auth, status=draft）
    WP-->>BE: {id, link}
    BE-->>FE: {id, edit_link}
    Note over FE: status = published，顯示後台連結
```

## 4. API 規格

| Method | Path | Request | Response |
|---|---|---|---|
| GET | `/api/health` | — | `{status, llm_mode, model}` |
| POST | `/api/outline` | `{topic, keywords[]}` | `{title, meta_description, sections: [{heading, points[]}]}` |
| POST | `/api/article` | `{topic, keywords[], outline}` | `{title, html}` |
| POST | `/api/publish` | `{title, html}` | `{id, status, link, edit_link}` |

錯誤一律回 `{"detail": "給人看的中文訊息"}`，前端直接拿 `detail` 顯示在 Toast。
- `422`：欄位格式錯（FastAPI 自動處理，例如 topic 空白）
- `502`：上游服務失敗（Claude 或 WordPress）

## 5. 前端狀態機

用 `useReducer` 管整個流程，**所有狀態轉移都寫在 `pipelineReducer.js` 一個地方**。

```mermaid
stateDiagram-v2
    [*] --> idle
    idle --> outlining: GENERATE
    outlining --> writing: OUTLINE_SUCCESS
    writing --> ready: ARTICLE_SUCCESS
    outlining --> failed: GENERATE_FAIL
    writing --> failed: GENERATE_FAIL
    failed --> outlining: GENERATE（重試）
    ready --> outlining: GENERATE（重新生成）
    ready --> publishing: PUBLISH
    publishing --> published: PUBLISH_SUCCESS
    publishing --> ready: PUBLISH_FAIL（Toast 提示，文章還在）
    published --> outlining: GENERATE
```

**為什麼用一個 `status`，而不是好幾個 `isLoading`、`step`、`isDone` 布林值？**
好幾個布林值會組合出不可能的狀態，例如 `isLoading=true` 但 `isDone=true`。改成一個 `status` 字串，畫面上每個元件都只看它：

| status | 生成按鈕 | 進度條 | 預覽卡片 | 發布按鈕 |
|---|---|---|---|---|
| idle | 可按 | 全灰 | 不顯示 | — |
| outlining | 鎖住 | Step 1 轉圈 | 不顯示 | — |
| writing | 鎖住 | Step 1 ✓、Step 2 轉圈 | 不顯示 | — |
| ready | 可按 | 全部 ✓ | 顯示 | 可按 |
| publishing | 鎖住 | 全部 ✓ | 顯示 | 轉圈、鎖住 |
| published | 可按 | 全部 ✓ | 顯示 + 後台連結 | 已發布 |
| failed | 可按（重試） | 出錯那步標紅 | 不顯示 | — |

**兩個 API 之間怎麼銜接（`App.jsx` 的 `handleGenerate`）**

```js
dispatch({ type: 'GENERATE' })                   // → outlining
const outline = await api.createOutline(...)     // Step 1
dispatch({ type: 'OUTLINE_SUCCESS', outline })   // → writing
const article = await api.createArticle(..., outline) // Step 2，大綱放在 payload
dispatch({ type: 'ARTICLE_SUCCESS', article })   // → ready
// 任何一步 throw → catch 裡 dispatch GENERATE_FAIL，並記下是哪一步失敗
```

## 6. Prompt 設計與 Pipeline 串接

### Step 1 怎麼穩定輸出 JSON：三層保護

1. **API 層**：用 Claude 的 Structured Outputs（`output_config.format` + JSON Schema），模型的輸出被限制成符合 schema 的 JSON。
2. **Prompt 層**：system prompt 說明每個欄位的意義和限制（標題要含主關鍵字、3–6 個段落、每段 2–4 個重點）。
3. **程式層**：後端再用 Pydantic 驗證一次；不合格就回 502，不會把壞資料丟給前端。

### Step 2 怎麼輸出合法 HTML：prompt 限制 + 後處理

1. **Prompt**：只准用 `<h1> <h2> <p> <ul> <li> <strong>`，不要 Markdown、不要 ``` 圍欄、不要 `<html>`/`<body>`；只輸出 HTML 本體。
   內容規則：`<h1>` 後先寫開場段落，主關鍵字要出現在第一段；不准編造統計數字或研究來源。
2. **後處理**（`content_writer.py`）：
   - 去掉模型偶爾加上的 ```html 圍欄
   - 用 nh3 白名單清洗：不在名單上的標籤一律移除
   - 檢查至少有一個 `<h2>` 和 `<p>`，否則視為失敗
3. **為什麼一定要清洗**：前端用 `dangerouslySetInnerHTML` 渲染預覽，如果 HTML 裡混進 `<script>`，就是 XSS。

### 怎麼調 Prompt（實際紀錄）

第一次真的跑完，發現三個 SEO 問題，改 prompt 後重跑，三個都解決：

| 問題 | 改了什麼 | 結果 |
|---|---|---|
| 標題寫「5 步驟」，內文卻是 6 段、也不是步驟 | Step 1：標題的數字要和段落對得上，對不上就別放數字 | 標題不再亂放數字 |
| 摘要約 140 字，超過 120 字 | Step 1：明確寫「不要超過 120 字」 | 110 字 |
| `<h1>` 後直接接 `<h2>`，主關鍵字到第二段才出現 | Step 2：先寫開場段落，主關鍵字放第一段 | 第一段就有主關鍵字 |

另外預防性地加上「不准編造統計數字和研究來源」。

**實測成本與速度**（`claude-opus-5-5`，effort 設 medium）：一篇約 45–50 秒（Step 1 約 17 秒、Step 2 約 30 秒），輸入約 2,700 tokens、輸出約 4,300 tokens，大約 0.1 美元。後端終端機每次呼叫都會印出 `[Claude] …` 用量紀錄。

### Pipeline 串接
- Step 1 的輸出（大綱 JSON）原封不動成為 Step 2 的輸入，Step 2 的 prompt 會附上大綱，要求「照大綱的段落順序寫」。
- Step 2 的 `title` 直接沿用大綱的 `title`，確保預覽和 WordPress 的標題一致。

## 7. WordPress 串接

### Authentication
- WordPress 後台 → 使用者 → 個人資料 → **應用程式密碼**，產生一組 24 字元的密碼。
- 後端用 HTTP Basic Auth：`requests.post(url, auth=(WP_USERNAME, WP_APP_PASSWORD), json=...)`。
- **踩雷點**：WordPress 預設只在 HTTPS 下開放應用程式密碼。本機用 HTTP，所以 `docker-compose.yml` 加了 `WP_ENVIRONMENT_TYPE=local`，後台才會出現這個選項。
- 網址用 `/?rest_route=/wp/v2/posts`，不管固定網址設定成什麼都能用；`/wp-json/...` 要先在後台改固定網址才會通。

### CORS
- **瀏覽器 → 後端**（:5173 → :8000）是跨來源，所以 FastAPI 加了 `CORSMiddleware`，只允許 `http://localhost:5173`。
- **後端 → WordPress** 是伺服器之間的請求，**沒有 CORS 問題**（CORS 是瀏覽器的規則）。
- 如果讓前端直接打 WordPress，就得在 WordPress 加 CORS header，而且密碼會暴露在瀏覽器裡 → 所以選擇由後端代理。

### 發布細節
- `status` 固定是 `draft`。
- 送出前會移除內文開頭的 `<h1>`，因為 WordPress 會把文章標題當 H1 顯示，重複的 H1 對 SEO 不好。

## 8. 錯誤處理（Task 4 加分題）

| 情境 | 在哪裡擋 | 使用者看到 |
|---|---|---|
| 主題空白 / 沒有關鍵字 | 前端表單驗證 | 欄位下方紅字，按鈕不送出 |
| 後端沒開 | `api.js` 捕捉 `fetch` 的 TypeError | Toast：「連不到後端伺服器」 |
| Claude key 錯誤 / 額度不足 | 後端捕捉 `anthropic.AuthenticationError` 等 | Toast 顯示原因，進度條標紅在出錯那步 |
| Claude 回傳格式壞掉 | 後端 JSON / HTML 驗證 | Toast：「大綱格式不正確，請重試」 |
| WordPress 密碼錯 | 後端看到 401 | Toast：「WordPress 帳號或應用程式密碼錯誤」，文章預覽保留 |
| WordPress 沒開 | 後端捕捉 `ConnectionError` | Toast：「連不到 WordPress」 |

**原則**：任何錯誤都不會讓整頁壞掉；生成失敗可以直接重試，發布失敗不會弄丟已生成的文章。

## 9. 檔案結構

```
ai-seo-agent/
├── README.md                 # 本機啟動說明（繳交必備）
├── docker-compose.yml        # WordPress + MySQL
├── docs/ARCHITECTURE.md      # 本文件
├── backend/
│   ├── requirements.txt
│   ├── .env.example          # 複製成 .env 後填入金鑰
│   └── app/
│       ├── main.py           # FastAPI 路由、CORS、錯誤轉換
│       ├── config.py         # 讀環境變數
│       ├── schemas.py        # Pydantic request / response 模型
│       ├── llm.py            # 呼叫 Claude 的共用函式
│       ├── wordpress.py      # 發布草稿
│       └── skills/
│           ├── outline_planner.py   # Step 1
│           └── content_writer.py    # Step 2
└── frontend/
    ├── .env.example
    └── src/
        ├── App.jsx                   # 流程控制（handleGenerate / handlePublish）
        ├── api.js                    # fetch 包裝、錯誤轉換
        ├── state/pipelineReducer.js  # 狀態機
        └── components/
            ├── TopicForm.jsx         # 主題 + 多筆關鍵字輸入
            ├── StepTracker.jsx       # Step 1 → Step 2 → 完成
            └── ArticlePreview.jsx    # HTML 預覽 + 發布按鈕
```

## 10. Mock 模式

`backend/.env` 設 `LLM_MODE=mock` 時，兩個 skill 不呼叫 Claude，改回傳固定的假資料（會故意等 1.5 秒，讓進度條看得到變化）。
- 開發前端時不用花 API 費用
- Demo 時網路不穩，可以切回 mock 當備案

## 11. 之後可以改進的地方

- 「取消生成」按鈕：用 `AbortController` 中斷進行中的 fetch
- 顯示每個 Step 花了幾秒
- 改用 SSE 串流，讓 Step 2 的文章邊寫邊出現
- 加上 Step 3「SEO 檢查」skill：檢查關鍵字密度、標題長度、摘要長度，不合格就自動修正
