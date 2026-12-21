const STEPS = [
  { label: 'Step 1 規劃文章大綱', activeText: '正在規劃文章大綱…' },
  { label: 'Step 2 撰寫 HTML 內文', activeText: '正在撰寫 HTML 內文…' },
  { label: '完成', activeText: '' },
]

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
    return <span className="h-5 w-5 animate-spin rounded-full border-2 border-indigo-200 border-t-indigo-600" />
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

export default function StepTracker({ status, failedStep, error, outline }) {
  const states = STEPS.map((_, i) => getStepState(i, status, failedStep))
  const activeIndex = states.indexOf('active')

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
              </span>
            </span>
            {i < STEPS.length - 1 && <span className="text-slate-300">➔</span>}
          </li>
        ))}
      </ol>

      {activeIndex >= 0 && <p className="text-sm text-indigo-600">{STEPS[activeIndex].activeText}</p>}
      {error && <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}（可以直接再按一次「生成文章」重試）</p>}

      {/* Step 1 完成後就能先看大綱，不用等 Step 2 */}
      {outline && (
        <details className="rounded-lg bg-slate-50 px-3 py-2 text-sm text-slate-600">
          <summary className="cursor-pointer font-medium text-slate-700">查看 Step 1 產生的大綱</summary>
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
          </div>
        </details>
      )}
    </section>
  )
}
