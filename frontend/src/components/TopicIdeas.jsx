import { useState } from 'react'
import { toast } from 'sonner'
import { api } from '../api'

/**
 * 自動選題：後端讀公司資料夾和 WordPress 上已有的文章，AI 提出幾個選題讓使用者挑。
 * 挑了之後用 onPick 把主題、關鍵字、品牌、CTA 填進表單；要不要生成，還是由使用者按「生成文章」決定。
 * 這裡的狀態跟生成文章的流程無關，所以放在元件自己裡面，不放進 pipelineReducer。
 */
export default function TopicIdeas({ onPick }) {
  const [plan, setPlan] = useState(null) // { ideas, materials, existing_posts, warnings }
  const [loading, setLoading] = useState(false)
  const [picked, setPicked] = useState('') // 目前選了哪個主題，用來標示卡片

  async function handlePlan() {
    setLoading(true)
    try {
      const result = await api.suggestTopics()
      setPlan(result)
      setPicked('')
      result.warnings.forEach((w) => toast.warning(w))
      if (result.ideas.length === 0) toast.info('沒有找到新的選題')
    } catch (err) {
      toast.error(`自動選題失敗：${err.message}`)
    } finally {
      setLoading(false) // 成功或失敗都要把 loading 關掉
    }
  }

  function handlePick(idea) {
    onPick(idea)
    setPicked(idea.topic)
    toast.success('已填入表單，確認內容後按「生成文章」')
  }

  return (
    <div className="space-y-3 rounded-lg border border-brand-100 bg-brand-50/60 p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-0.5">
          <p className="text-sm font-medium text-slate-700">還不知道要寫什麼？</p>
          <p className="text-xs text-slate-500">AI 會讀公司資料夾和網站上已有的文章，提出選題讓你挑。</p>
        </div>
        <button
          type="button"
          onClick={handlePlan}
          disabled={loading}
          className="flex items-center gap-1.5 rounded-full border border-brand-600 px-4 py-1.5 text-sm font-semibold text-brand-700 hover:bg-white disabled:cursor-not-allowed disabled:border-slate-300 disabled:text-slate-400"
        >
          {loading && (
            <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-brand-200 border-t-brand-600" />
          )}
          {loading ? '選題中…' : plan ? '重新選題' : '自動選題'}
        </button>
      </div>

      {plan && plan.ideas.length > 0 && (
        <>
          <p className="text-xs text-slate-500">
            讀了 {plan.materials.length} 份公司資料（{plan.materials.join('、')}），避開網站上已有的{' '}
            {plan.existing_posts} 篇文章。點一個選題填入表單：
          </p>
          <ul className="space-y-2">
            {plan.ideas.map((idea) => {
              const isPicked = idea.topic === picked
              return (
                <li key={idea.topic}>
                  <button
                    type="button"
                    onClick={() => handlePick(idea)}
                    className={`w-full space-y-1.5 rounded-lg border bg-white p-3 text-left transition hover:border-brand-600 disabled:cursor-not-allowed disabled:opacity-60 ${
                      isPicked ? 'border-brand-600 ring-2 ring-brand-200' : 'border-slate-200'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <span className="font-medium text-slate-800">{idea.topic}</span>
                      <span className="shrink-0 text-xs font-medium text-brand-600">
                        {isPicked ? '✓ 已填入' : '用這個 →'}
                      </span>
                    </div>
                    <p className="text-sm text-slate-500">{idea.reason}</p>
                    <div className="flex flex-wrap items-center gap-1.5 text-xs">
                      {idea.keywords.map((kw) => (
                        <span key={kw} className="rounded-full bg-brand-50 px-2 py-0.5 text-brand-700">
                          {kw}
                        </span>
                      ))}
                      {idea.brand && <span className="text-slate-400">｜推廣：{idea.brand}</span>}
                      {idea.cta && <span className="text-slate-400">｜行動：{idea.cta}</span>}
                      {idea.source && <span className="text-slate-400">｜根據 {idea.source}</span>}
                    </div>
                  </button>
                </li>
              )
            })}
          </ul>
        </>
      )}
    </div>
  )
}
