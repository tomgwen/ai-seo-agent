import { useEffect, useState } from 'react'
import { isGenerating } from '../state/pipelineReducer'
import { formatSeconds, stepDurations } from '../state/stepTiming'

const STEPS = [
  { key: 'outline', label: 'Step 1 規劃文章大綱', activeText: '正在規劃文章大綱…' },
  { key: 'article', label: 'Step 2 撰寫 HTML 內文', activeText: '正在撰寫 HTML 內文…' },
  { key: 'done', label: '完成', activeText: '' },
]

/**
 * 生成中每 0.25 秒更新一次「現在時間」，讓秒數跟著跑；沒在生成就不開計時器。
 * 秒數只跟畫面有關，所以計時器放在這個元件裡，不放進 pipelineReducer。
 */
function useNow(active) {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    if (!active) return
    setNow(Date.now())
    const id = setInterval(() => setNow(Date.now()), 250)
    return () => clearInterval(id) // 生成結束或元件移除時，一定要清掉計時器
  }, [active])
  return now
}

/**
 * 根據目前的 status，算出第 index 個步驟該顯示什麼狀態：
 * 'pending'（還沒到）| 'active'（進行中）| 'done'（完成）| 'error'（失敗）
 */
function getStepState(index, status, failedStep) {
  if (status === 'failed') {
    const failedIndex = failedStep === 'outline' ? 0 : 1
    if (index < failedIndex) return 'done'
    if (index === failedIndex) return 'error'
    return 'pending'
  }
  // outlining 停在第 0 步、writing 停在第 1 步；ready 之後全部完成
  const current = { outlining: 0, writing: 1 }[status] ?? STEPS.length
  if (index < current) return 'done'
  if (index === current) return 'active'
  return 'pending'
}

function StepIcon({ state }) {
  if (state === 'active') {
    return <span className="h-5 w-5 animate-spin rounded-full border-2 border-brand-200 border-t-brand-600" />
  }
  const styles = {
    done: 'bg-green-500 text-white',
    error: 'bg-red-500 text-white',
    pending: 'border-2 border-slate-300 text-transparent',
  }
  return (
    <span className={`flex h-5 w-5 items-center justify-center rounded-full text-xs ${styles[state]}`}>
      {state === 'done' ? '✓' : state === 'error' ? '✕' : ''}
    </span>
  )
}

export default function StepTracker({ status, failedStep, error, outline, timing }) {
  const states = STEPS.map((_, i) => getStepState(i, status, failedStep))
  const activeIndex = states.indexOf('active')

  const now = useNow(isGenerating(status))
  const durations = stepDurations(timing, now)
  // 「完成」後面顯示總共花了幾秒
  durations.done =
    states[2] === 'done' && durations.outline != null && durations.article != null
      ? durations.outline + durations.article
      : null

  return (
    <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <ol className="flex flex-wrap items-center gap-x-3 gap-y-2">
        {STEPS.map((step, i) => (
          <li key={step.label} className="flex items-center gap-3">
            <span className="flex items-center gap-2">
              <StepIcon state={states[i]} />
              <span
                className={`text-sm ${
                  states[i] === 'pending'
                    ? 'text-slate-400'
                    : states[i] === 'error'
                      ? 'font-medium text-red-600'
                      : 'font-medium text-slate-800'
                }`}
              >
                {step.label}
                {states[i] !== 'pending' && durations[step.key] != null && (
                  <span className="ml-1.5 font-normal text-slate-400 tabular-nums">
                    {step.key === 'done' ? '共 ' : ''}
                    {formatSeconds(durations[step.key])}
                  </span>
                )}
              </span>
            </span>
            {i < STEPS.length - 1 && <span className="text-slate-300">➔</span>}
          </li>
        ))}
      </ol>

      {activeIndex >= 0 && <p className="text-sm text-brand-600">{STEPS[activeIndex].activeText}</p>}
      {error && <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}（可以直接再按一次「生成文章」重試）</p>}

      {/* Step 1 完成後就能先看大綱，不用等 Step 2 */}
      {outline && (
        <details className="rounded-lg bg-slate-50 px-3 py-2 text-sm text-slate-600">
          <summary className="cursor-pointer font-medium text-slate-700">
            查看 Step 1 產生的大綱
            {outline.references.length > 0 && `（參考了 ${outline.references.length} 篇網路文章）`}
          </summary>
          <div className="mt-2 space-y-2">
            <p>
              <span className="font-medium">標題：</span>
              {outline.title}
            </p>
            <p>
              <span className="font-medium">摘要：</span>
              {outline.meta_description}
            </p>
            <ol className="list-decimal space-y-1 pl-5">
              {outline.sections.map((s) => (
                <li key={s.heading}>
                  {s.heading}
                  <span className="text-slate-400">　{s.points.join('、')}</span>
                </li>
              ))}
            </ol>

            {/* 有開網路研究才會有：研究摘要 + 參考來源（網址來自搜尋結果，不是 AI 自己寫的） */}
            {outline.research_notes && (
              <div className="space-y-1 border-t border-slate-200 pt-2">
                <p className="font-medium">網路研究摘要：</p>
                <p className="whitespace-pre-line text-slate-500">{outline.research_notes}</p>
              </div>
            )}
            {outline.references.length > 0 && (
              <div className="space-y-1">
                <p className="font-medium">參考來源：</p>
                <ul className="list-disc space-y-0.5 pl-5">
                  {outline.references.map((r) => (
                    <li key={r.url}>
                      <a href={r.url} target="_blank" rel="noreferrer" className="text-brand-600 underline">
                        {r.title}
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </details>
      )}
    </section>
  )
}
