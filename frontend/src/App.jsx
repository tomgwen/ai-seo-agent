import { useReducer } from 'react'
import { Toaster, toast } from 'sonner'
import { api } from './api'
import { initialState, isGenerating, pipelineReducer } from './state/pipelineReducer'
import TopicForm from './components/TopicForm'
import StepTracker from './components/StepTracker'
import ArticlePreview from './components/ArticlePreview'

export default function App() {
  const [state, dispatch] = useReducer(pipelineReducer, initialState)
  const busy = isGenerating(state.status) || state.status === 'publishing'

  /**
   * 按「生成」：依序呼叫兩個 API，每完成一步就 dispatch 一次，畫面跟著變。
   * input = { topic, keywords, brand, cta, research }（brand、cta、research 是選填）
   * at: Date.now() 是給進度條算秒數用的；reducer 要保持純函式，所以時間在這裡取
   */
  async function handleGenerate(input) {
    dispatch({ type: 'GENERATE', at: Date.now() }) // → outlining

    // Step 1
    let outline
    try {
      outline = await api.createOutline(input)
      dispatch({ type: 'OUTLINE_SUCCESS', outline, at: Date.now() }) // → writing
    } catch (err) {
      dispatch({ type: 'GENERATE_FAIL', step: 'outline', error: err.message, at: Date.now() })
      toast.error(`Step 1 失敗：${err.message}`)
      return // Step 1 失敗就不跑 Step 2
    }

    // Step 2
    // 這裡用區域變數 outline，不用 state.outline：
    // dispatch 之後 state 要等下一次 render 才會更新，這個函式裡的 state 還是舊的
    try {
      const article = await api.createArticle({ ...input, outline })
      dispatch({ type: 'ARTICLE_SUCCESS', article, at: Date.now() }) // → ready
      toast.success('文章生成完成')
    } catch (err) {
      dispatch({ type: 'GENERATE_FAIL', step: 'article', error: err.message, at: Date.now() })
      toast.error(`Step 2 失敗：${err.message}`)
    }
  }

  /**
   * 按「發布到 WordPress」
   */
  async function handlePublish() {
    dispatch({ type: 'PUBLISH' }) // → publishing
    try {
      // article 裡有 title、slug、meta_description、html，api.publish 會挑出這四個送出
      const post = await api.publish(state.article)
      dispatch({ type: 'PUBLISH_SUCCESS', post }) // → published
      toast.success('已發布到 WordPress（草稿）')
    } catch (err) {
      dispatch({ type: 'PUBLISH_FAIL', error: err.message }) // → 退回 ready，文章保留
      toast.error(`發布失敗：${err.message}`)
    }
  }

  return (
    <div className="min-h-screen">
      <Toaster richColors position="top-center" />

      {/* 頂部導覽列 */}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
          <span className="flex items-center gap-2.5 text-lg font-semibold tracking-wide text-slate-800">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-brand-600 to-brand-900 text-sm font-bold text-white">
              AI
            </span>
            SEO 文章 Agent
          </span>
          <span className="hidden text-sm font-semibold text-slate-500 sm:block">AI 內容行銷自動化</span>
        </div>
      </header>

      {/* 主視覺 */}
      <section className="hero text-white">
        <div className="relative mx-auto max-w-5xl px-6 pb-28 pt-16 sm:pt-20">
          <p className="mb-3 text-sm font-semibold tracking-[0.2em] text-brand-200">AI SEO CONTENT AGENT</p>
          <h1 className="text-3xl font-semibold leading-tight tracking-[2px] sm:text-5xl">
            一鍵產出 SEO 行銷文章
          </h1>
          <p className="mt-4 max-w-3xl text-base leading-relaxed text-white/80 sm:text-lg">
            輸入主題和關鍵字，AI 先規劃大綱、再寫成 HTML 文章，最後發布到 WordPress 草稿。
          </p>
          <ol className="mt-8 flex flex-wrap items-center gap-3 text-sm font-semibold">
            {['規劃大綱', '撰寫內文', '發布 WordPress'].map((label, i) => (
              <li key={label} className="flex items-center gap-3">
                <span className="rounded-full border border-white/70 px-4 py-1.5">
                  {i + 1}. {label}
                </span>
                {i < 2 && <span className="text-white/50">→</span>}
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* 表單卡片往上疊在主視覺底部 */}
      <main className="relative mx-auto -mt-16 max-w-3xl space-y-6 px-4 pb-16">
        <TopicForm disabled={busy} onSubmit={handleGenerate} />

        {state.status !== 'idle' && (
          <StepTracker
            status={state.status}
            failedStep={state.failedStep}
            error={state.status === 'failed' ? state.error : null}
            outline={state.outline}
            timing={state.timing}
          />
        )}

        {state.article && (
          <ArticlePreview
            article={state.article}
            status={state.status}
            post={state.post}
            onPublish={handlePublish}
          />
        )}
      </main>
    </div>
  )
}
