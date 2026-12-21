import { useState } from 'react'

const MAX_KEYWORDS = 10

/**
 * 輸入表單：文章主題 + 多筆關鍵字（按 Enter 或逗號新增）。
 * 送出前先在前端檢查空欄位（Task 4）。
 */
export default function TopicForm({ disabled, onSubmit }) {
  const [topic, setTopic] = useState('')
  const [keywords, setKeywords] = useState([])
  const [keywordInput, setKeywordInput] = useState('')
  const [errors, setErrors] = useState({})

  // 把新的字加進關鍵字清單（去空白、不重複、最多 10 個）
  function addKeywords(words) {
    setKeywords((prev) => {
      const next = [...prev]
      for (const w of words.map((w) => w.trim()).filter(Boolean)) {
        if (!next.includes(w) && next.length < MAX_KEYWORDS) next.push(w)
      }
      return next
    })
    setErrors((e) => ({ ...e, keywords: undefined }))
  }

  function handleKeywordChange(e) {
    const value = e.target.value
    // 打了逗號（半形或全形）就切開：逗號前面的變成關鍵字，後面的留在輸入框
    if (/[,，]/.test(value)) {
      const parts = value.split(/[,，]/)
      addKeywords(parts.slice(0, -1))
      setKeywordInput(parts.at(-1))
    } else {
      setKeywordInput(value)
    }
  }

  function handleKeywordKeyDown(e) {
    // 注音輸入法選字時按的 Enter 不算，不然會加進打到一半的字
    if (e.nativeEvent.isComposing) return
    if (e.key === 'Enter') {
      e.preventDefault()
      addKeywords([keywordInput])
      setKeywordInput('')
    } else if (e.key === 'Backspace' && keywordInput === '' && keywords.length > 0) {
      // 輸入框是空的時候按退格，刪掉最後一個關鍵字
      setKeywords(keywords.slice(0, -1))
    }
  }

  function removeKeyword(target) {
    setKeywords(keywords.filter((k) => k !== target))
  }

  function handleSubmit(e) {
    e.preventDefault()

    // 輸入框裡還沒按 Enter 的字也算進去
    const pending = keywordInput.trim()
    const allKeywords =
      pending && !keywords.includes(pending) && keywords.length < MAX_KEYWORDS
        ? [...keywords, pending]
        : keywords

    const newErrors = {}
    if (!topic.trim()) newErrors.topic = '請輸入文章主題'
    if (allKeywords.length === 0) newErrors.keywords = '請至少輸入一個關鍵字'
    setErrors(newErrors)
    if (Object.keys(newErrors).length > 0) return

    setKeywords(allKeywords)
    setKeywordInput('')
    onSubmit({ topic: topic.trim(), keywords: allKeywords })
  }

  return (
    <form
      onSubmit={handleSubmit}
      noValidate
      className="space-y-5 rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
    >
      <fieldset disabled={disabled} className="space-y-5">
        <div className="space-y-1.5">
          <label htmlFor="topic" className="block text-sm font-medium text-slate-700">
            文章主題
          </label>
          <input
            id="topic"
            value={topic}
            onChange={(e) => {
              setTopic(e.target.value)
              setErrors((er) => ({ ...er, topic: undefined }))
            }}
            placeholder="例如：中小企業如何用 AI 做內容行銷"
            maxLength={200}
            className={`w-full rounded-lg border px-3 py-2 outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-100 ${
              errors.topic ? 'border-red-400' : 'border-slate-300'
            }`}
          />
          {errors.topic && <p className="text-sm text-red-600">{errors.topic}</p>}
        </div>

        <div className="space-y-1.5">
          <label htmlFor="keywords" className="block text-sm font-medium text-slate-700">
            關鍵字 <span className="font-normal text-slate-400">（按 Enter 或逗號新增，第一個是主關鍵字）</span>
          </label>
          <div
            className={`flex flex-wrap items-center gap-2 rounded-lg border px-2 py-2 focus-within:ring-2 focus-within:ring-indigo-200 ${
              errors.keywords ? 'border-red-400' : 'border-slate-300'
            } ${disabled ? 'bg-slate-100' : ''}`}
          >
            {keywords.map((kw, i) => (
              <span
                key={kw}
                className={`flex items-center gap-1 rounded-full px-2.5 py-0.5 text-sm ${
                  i === 0 ? 'bg-indigo-600 text-white' : 'bg-indigo-50 text-indigo-700'
                }`}
              >
                {kw}
                <button
                  type="button"
                  onClick={() => removeKeyword(kw)}
                  aria-label={`移除 ${kw}`}
                  className="opacity-70 hover:opacity-100"
                >
                  ×
                </button>
              </span>
            ))}
            <input
              id="keywords"
              value={keywordInput}
              onChange={handleKeywordChange}
              onKeyDown={handleKeywordKeyDown}
              placeholder={keywords.length === 0 ? '例如：AI 行銷、內容策略、SEO' : ''}
              className="min-w-[8rem] flex-1 bg-transparent px-1 py-0.5 outline-none"
            />
          </div>
          {errors.keywords && <p className="text-sm text-red-600">{errors.keywords}</p>}
        </div>

        <button
          type="submit"
          className="w-full rounded-lg bg-indigo-600 py-2.5 font-medium text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
        >
          {disabled ? '處理中…' : '生成文章'}
        </button>
      </fieldset>
    </form>
  )
}
