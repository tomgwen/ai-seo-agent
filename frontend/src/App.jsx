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
   */
  async function handleGenerate({ topic, keywords }) {
    dispatch({ type: 'GENERATE' }) // → outlining

    // Step 1
    let outline
    try {
      outline = await api.createOutline({ topic, keywords })
      dispatch({ type: 'OUTLINE_SUCCESS', outline }) // → writing
    } catch (err) {
      dispatch({ type: 'GENERATE_FAIL', step: 'outline', error: err.message })
      toast.error(`Step 1 失敗：${err.message}`)
      return // Step 1 失敗就不跑 Step 2
    }

    // Step 2
    // 這裡用區域變數 outline，不用 state.outline：
    // dispatch 之後 state 要等下一次 render 才會更新，這個函式裡的 state 還是舊的
    try {
      const article = await api.createArticle({ topic, keywords, outline })
      dispatch({ type: 'ARTICLE_SUCCESS', article }) // → ready
      toast.success('文章生成完成')
    } catch (err) {
      dispatch({ type: 'GENERATE_FAIL', step: 'article', error: err.message })
      toast.error(`Step 2 失敗：${err.message}`)
    }
  }

  /**
   * 按「發布到 WordPress」
   */
  async function handlePublish() {
    dispatch({ type: 'PUBLISH' }) // → publishing
    try {
      const post = await api.publish({ title: state.article.title, html: state.article.html })
      dispatch({ type: 'PUBLISH_SUCCESS', post }) // → published
      toast.success('已發布到 WordPress（草稿）')
    } catch (err) {
      dispatch({ type: 'PUBLISH_FAIL', error: err.message }) // → 退回 ready，文章保留
      toast.error(`發布失敗：${err.message}`)
    }
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Toaster richColors position="top-center" />
      <main className="mx-auto max-w-3xl space-y-6 px-4 py-10">
        <header className="space-y-1">
          <h1 className="text-2xl font-bold text-slate-900">AI SEO 文章 Agent</h1>
          <p className="text-sm text-slate-500">
            輸入主題和關鍵字，AI 會先規劃大綱、再寫成文章，最後發布到 WordPress。
          </p>
        </header>

        <TopicForm disabled={busy} onSubmit={handleGenerate} />

        {state.status !== 'idle' && (
          <StepTracker
            status={state.status}
            failedStep={state.failedStep}
            error={state.status === 'failed' ? state.error : null}
            outline={state.outline}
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
